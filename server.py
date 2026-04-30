"""
Local FastAPI server wrapping the gap analyzer Lambda handler.
Supports both regular POST and streaming SSE for progress updates.

Usage:
    AWS_PROFILE=tca-dev uvicorn server:app --reload --port 8000

Endpoints:
    POST /analyze          → JSON response (same as Lambda)
    POST /analyze/stream   → SSE stream with progress events
"""

import asyncio
import json
import logging
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agents import critic_agent, csv_agent, mapper_agent, scorer_agent

logging.basicConfig(level=logging.INFO, format="%(name)s — %(message)s")

app = FastAPI(title="Gap Analyzer")

_origins = os.getenv("ALLOWED_ORIGINS", "*")
allowed_origins = [o.strip() for o in _origins.split(",")] if _origins != "*" else ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    file_content: str


def sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


async def run_pipeline_stream(file_content: str):
    try:
        yield sse("progress", {"stage": 1, "message": "Parsing CSV columns..."})
        headers = await asyncio.to_thread(csv_agent.extract_headers, file_content)
        column_samples = await asyncio.to_thread(csv_agent.get_column_samples, file_content)
        yield sse("progress", {"stage": 1, "message": f"Found {len(headers)} columns", "columns": headers})

        yield sse("progress", {"stage": 2, "message": "Mapping fields (LLM)..."})
        raw_mappings = await asyncio.to_thread(mapper_agent.map_all_fields, headers, column_samples)
        proposed = sum(1 for v in raw_mappings.values() if v and v.get("from"))
        yield sse("progress", {"stage": 2, "message": f"Proposed {proposed} mappings"})

        yield sse("progress", {"stage": 3, "message": "Validating mappings (LLM critic)..."})
        validated = await asyncio.to_thread(critic_agent.validate_all_mappings, raw_mappings, headers, column_samples)
        approved = sum(1 for v in validated.values() if v["verdict"] == "APPROVED")
        yield sse("progress", {"stage": 3, "message": f"Approved {approved} mappings"})

        yield sse("progress", {"stage": 4, "message": "Calculating readiness score..."})
        summary, readiness_score = scorer_agent.calculate_score(validated)

        yield sse("result", {"summary": summary, "readiness_score": readiness_score})

    except Exception as e:
        yield sse("error", {"message": str(e)})


@app.post("/analyze")
async def analyze(req: AnalyzeRequest):
    from handler import lambda_handler
    result = await asyncio.to_thread(lambda_handler, {"file_content": req.file_content}, None)
    status_code = result.get("statusCode", 200)
    if status_code != 200:
        raise HTTPException(status_code=status_code, detail=result["body"])
    return result["body"]


@app.post("/analyze/stream")
async def analyze_stream(req: AnalyzeRequest):
    return StreamingResponse(
        run_pipeline_stream(req.file_content),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
