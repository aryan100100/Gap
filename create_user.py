#!/usr/bin/env python3
"""
CLI utility to create or update users in the Gap Analyzer DynamoDB table.

Usage:
    AWS_PROFILE=tca-dev python create_user.py dev@local.test devpass
"""

import argparse
import sys

# Add current directory to path to import database module
sys.path.append(".")

try:
    from database import init_db
    from database.user import create_user
    from database.user.roles import UserRole
except ImportError:
    print("Error: Could not import the database package. Make sure you are in the gap-analyser-agent directory.")
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Create or update a user in the Gap Analyzer DynamoDB table.")
    parser.add_argument("email", help="Email address of the user")
    parser.add_argument("password", help="Plain-text password for the user")
    parser.add_argument(
        "--role",
        default=UserRole.CLIENT.value,
        choices=[r.value for r in UserRole],
        help=f"User role (default: {UserRole.CLIENT.value})",
    )

    args = parser.parse_args()

    print(f"Creating user '{args.email}' with role '{args.role}' in DynamoDB...")
    try:
        init_db()
        create_user(args.email, args.password, role=args.role)
        print("Success! User has been securely hashed and stored in DynamoDB.")
    except Exception as e:
        print(f"Error creating user: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
