"""
Role definitions and permission mappings for the Gap Analyser.

This module is the single source of truth for all authorization rules.
To add a new role or permission, simply update the UserRole enum and
ROLE_PERMISSIONS dictionary — no database migration required.
"""

from enum import Enum


class UserRole(str, Enum):
    """Supported user roles."""
    ADMIN = "admin"
    CLIENT = "client"


# Maps each role to a list of granular permission strings.
# The wildcard "*" grants access to all current and future permissions.
ROLE_PERMISSIONS: dict[str, list[str]] = {
    UserRole.ADMIN: [
        "*",
    ],
    UserRole.CLIENT: [
        "analysis:run",
    ],
}
