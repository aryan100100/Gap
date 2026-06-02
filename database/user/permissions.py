"""
Reusable FastAPI permission dependencies for route-level access control.

Usage in server.py:
    from database.user.permissions import RequirePermission

    @app.post("/analyze")
    async def analyze(
        req: AnalyzeRequest,
        _: dict = Depends(RequirePermission("analysis:run"))
    ):
        ...
"""

import logging

from fastapi import Depends, HTTPException, Request, status

from .roles import ROLE_PERMISSIONS

LOGGER = logging.getLogger(__name__)


def _get_token_data(request: Request) -> dict:
    """
    Extract the decoded JWT payload stored by jwt_auth_middleware.
    This dependency bridges the middleware and route-level permission checks.
    """
    # 1. If the middleware caught an authentication error (invalid/missing token), raise it now
    auth_error = getattr(request.state, "auth_error", None)
    if auth_error:
        raise auth_error

    # 2. Extract token payload (should be present if there was no auth error)
    token_data = getattr(request.state, "token_data", None)
    if token_data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided",
        )
    return token_data


class RequirePermission:
    """
    Callable dependency that enforces a specific permission on a route.

    Checks (in order):
      1. Wildcard ("*") in the role's permissions → instant access
      2. Required permission in the role's permissions → access granted
      3. Otherwise → 403 Forbidden

    Args:
        required_permission: The permission string to enforce (e.g., "analysis:run").
    """

    def __init__(self, required_permission: str):
        self.required_permission = required_permission

    def __call__(self, token_data: dict = Depends(_get_token_data)) -> dict:
        user_role = token_data.get("role", "")
        role_perms = ROLE_PERMISSIONS.get(user_role, [])

        # Wildcard grants access to everything
        if "*" in role_perms:
            return token_data

        # Check for the specific required permission
        if self.required_permission in role_perms:
            return token_data

        # Access denied
        LOGGER.warning(
            f"Permission denied: role='{user_role}' lacks '{self.required_permission}'"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Permission denied. Required: {self.required_permission}",
        )
