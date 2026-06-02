"""
FastAPI server wrapping the gap analyzer pipeline.
Supports both regular POST and streaming SSE for progress updates.

Usage:
    AWS_PROFILE=tca-dev uvicorn server:app --reload --port 8000

Endpoints:
    POST /analyze          → JSON response (same as Lambda)
    POST /analyze/stream   → SSE stream with progress events
"""

import asyncio
import io
import json
import logging
import os
from contextlib import asynccontextmanager

import pandas as pd
from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from agents import critic_agent, csv_agent, mapper_agent, scorer_agent, validator_agent
from agents.validator_agent import CSVValidationError
from auth import create_token, verify_token
from database import init_db
from database.user import verify_user, RequirePermission


class _ColoredFormatter(logging.Formatter):
    _RESET = "\033[0m"
    _BOLD = "\033[1m"
    _DIM = "\033[2m"

    # Per-agent colors
    _AGENT = {
        "agents.csv_agent":    "\033[36m",   # cyan
        "agents.mapper_agent": "\033[34m",   # blue
        "agents.critic_agent": "\033[35m",   # magenta
        "agents.scorer_agent": "\033[32m",   # green
        "__main__":            "\033[37m",   # white
        "server":              "\033[37m",   # white
    }
    # Per-level overrides (take precedence over agent color)
    _LEVEL = {
        logging.WARNING:  "\033[33m",        # yellow
        logging.ERROR:    "\033[31m",        # red
        logging.CRITICAL: "\033[31;1m",      # bold red
    }
    _INFRA = _DIM  # botocore / langchain noise

    def format(self, record: logging.LogRecord) -> str:
        color = (
            self._LEVEL.get(record.levelno)
            or self._AGENT.get(record.name)
            or self._INFRA
        )
        # Short label: strip "agents." prefix for readability
        label = record.name.replace("agents.", "")
        level = record.levelname[0]  # I / W / E / C
        msg = record.getMessage()
        return f"{color}[{level}] {label} — {msg}{self._RESET}"


def _configure_loggers() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(_ColoredFormatter())

    # Agent loggers — colored, isolated from uvicorn's root logger
    agent_names = [
        "agents.csv_agent",
        "agents.mapper_agent",
        "agents.critic_agent",
        "agents.scorer_agent",
    ]
    for name in agent_names:
        lg = logging.getLogger(name)
        lg.handlers = [handler]
        lg.propagate = False
        lg.setLevel(logging.DEBUG)

    # Infrastructure loggers — dim, also isolated
    for name in ["langchain_aws", "botocore", "langchain_core"]:
        lg = logging.getLogger(name)
        lg.handlers = [handler]
        lg.propagate = False
        lg.setLevel(logging.INFO)


_configure_loggers()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: ensure the DynamoDB users table exists."""
    await asyncio.to_thread(init_db)
    yield


app = FastAPI(title="Gap Analyzer", lifespan=lifespan)

_origins = os.getenv("ALLOWED_ORIGINS", "*")
allowed_origins = [o.strip() for o in _origins.split(",")] if _origins != "*" else ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def jwt_auth_middleware(request: Request, call_next):
    # CORS preflight requests should always pass through
    if request.method == "OPTIONS":
        return await call_next(request)

    try:
        # Attempt to decode the JWT and store payload on request.state
        # Downstream dependencies (RequirePermission) will decide if this is required
        auth_header = request.headers.get("Authorization")
        if auth_header:
            request.state.token_data = verify_token(auth_header)
            request.state.auth_error = None
        else:
            request.state.token_data = None
            request.state.auth_error = HTTPException(
                status_code=401, detail="Missing or malformed Authorization header"
            )
    except HTTPException as e:
        # If the token is invalid/expired, store the error silently.
        # The route dependency will raise it if the route is protected.
        request.state.token_data = None
        request.state.auth_error = e

    return await call_next(request)


class TokenRequest(BaseModel):
    email: str
    password: str


class AnalyzeRequest(BaseModel):
    file_content: str
    use_case: str = "UC1"


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/token", summary="Get a JWT token — valid for 24 hours")
async def get_token(req: TokenRequest):
    user = await asyncio.to_thread(verify_user, req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_token(role=user.role)
    return {"token": token, "expires_in": "24h"}


def sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


async def run_pipeline_stream(file_content: str, use_case: str = "UC1"):
    try:
        from models import get_model_for_use_case
        model_class = get_model_for_use_case(use_case)

        yield sse("progress", {"stage": 0, "message": "Validating file structure..."})
        await asyncio.to_thread(validator_agent.validate_csv_structure, file_content)
        yield sse("progress", {"stage": 0, "message": "File structure valid — header row confirmed"})

        yield sse("progress", {"stage": 1, "message": "Parsing CSV columns..."})
        headers = await asyncio.to_thread(csv_agent.extract_headers, file_content)
        column_samples = await asyncio.to_thread(csv_agent.get_column_samples, file_content)
        yield sse("progress", {"stage": 1, "message": f"Found {len(headers)} columns", "columns": headers})

        yield sse("progress", {"stage": 2, "message": "Mapping fields (LLM)..."})
        raw_mappings = await asyncio.to_thread(
            mapper_agent.map_all_fields, headers, column_samples, model_class, use_case
        )
        proposed = sum(1 for v in raw_mappings.values() if v and v.get("from"))
        yield sse("progress", {"stage": 2, "message": f"Proposed {proposed} mappings"})

        yield sse("progress", {"stage": 3, "message": "Validating mappings (LLM critic)..."})
        validated = await asyncio.to_thread(
            critic_agent.validate_all_mappings, raw_mappings, headers, column_samples, model_class
        )
        approved = sum(1 for v in validated.values() if v["verdict"] == "APPROVED")
        yield sse("progress", {"stage": 3, "message": f"Approved {approved} mappings"})

        yield sse("progress", {"stage": 4, "message": "Calculating readiness score..."})
        confidence_map = {f: v.get("confidence", 0.0) for f, v in raw_mappings.items()}
        summary, readiness_score, breakdown = scorer_agent.calculate_score(
            validated, confidence_map, column_samples, model_class
        )

        yield sse("result", {"summary": summary, "readiness_score": readiness_score, "breakdown": breakdown})

    except Exception as e:
        yield sse("error", {"message": str(e)})


@app.post("/analyze")
async def analyze(req: AnalyzeRequest, _: dict = Depends(RequirePermission("analysis:run"))):
    from handler import lambda_handler
    result = await asyncio.to_thread(
        lambda_handler, {"file_content": req.file_content, "use_case": req.use_case}, None
    )
    status_code = result.get("statusCode", 200)
    if status_code != 200:
        raise HTTPException(status_code=status_code, detail=result["body"])
    return result["body"]


@app.post("/analyze/stream")
async def analyze_stream(req: AnalyzeRequest, _: dict = Depends(RequirePermission("analysis:run"))):
    return StreamingResponse(
        run_pipeline_stream(req.file_content, req.use_case),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/analyze/upload/stream")
async def analyze_upload_stream(file: UploadFile = File(...), use_case: str = "UC1", _: dict = Depends(RequirePermission("analysis:run"))):
    contents = await file.read()
    filename = file.filename or ""

    if filename.endswith(".csv"):
        file_content = contents.decode("utf-8")
    elif filename.endswith((".xlsx", ".xls", ".ods")):
        df = pd.read_excel(io.BytesIO(contents), sheet_name=0)
        file_content = df.to_csv(index=False)
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{filename}'. Accepted: .csv, .xlsx, .xls, .ods",
        )

    return StreamingResponse(
        run_pipeline_stream(file_content, use_case),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
