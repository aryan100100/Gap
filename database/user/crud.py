import logging
from typing import Optional
import bcrypt
from datetime import datetime, timezone
from pynamodb.exceptions import DoesNotExist

from .models import User

LOGGER = logging.getLogger(__name__)


def _hash_password(password: str) -> str:
    """Hash a plain-text password with bcrypt and return the hash string."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify_password(password: str, password_hash: str) -> bool:
    """Verify a plain-text password against a bcrypt hash."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def get_user_by_email(email: str) -> Optional[User]:
    """
    Retrieve a user by their email address using the GSI.
    """
    try:
        # Query the GSI. Since email should be unique conceptually, 
        # we expect at most 1 item. We take the first one if it exists.
        results = User.email_index.query(email.lower().strip())
        for user in results:
            return user
        return None
    except DoesNotExist:
        return None
    except Exception as e:
        LOGGER.error(f"Error querying user by email '{email}': {e}")
        return None


def create_user(email: str, password: str, role: str = "client") -> User:
    """
    Create a new user with a bcrypt-hashed password.

    Args:
        email:    User's email address.
        password: Plain-text password (will be hashed before storage).
        role:     User role (defaults to "client").

    Returns:
        The created User object.
    """
    # Check if user already exists
    existing_user = get_user_by_email(email)
    if existing_user:
        # Update password and role for existing user instead of creating duplicate email
        existing_user.password_hash = _hash_password(password)
        existing_user.role = role
        existing_user.updated_at = datetime.now(timezone.utc)
        existing_user.save()
        LOGGER.info(f"User '{email}' already existed. Password and role updated.")
        return existing_user

    user = User(
        email=email.lower().strip(),
        password_hash=_hash_password(password),
        role=role,
    )
    user.save()
    LOGGER.info(f"User '{email}' created with ID '{user.id}' and role '{role}'.")
    return user


def verify_user(email: str, password: str) -> Optional[User]:
    """
    Verify a user's credentials against the DynamoDB table.

    Args:
        email:    User's email address.
        password: Plain-text password to verify.

    Returns:
        The User object if credentials are valid, None otherwise.
    """
    user = get_user_by_email(email)
    if not user:
        LOGGER.warning(f"Login attempt for non-existent user: {email}")
        return None

    if not _verify_password(password, user.password_hash):
        return None

    return user
