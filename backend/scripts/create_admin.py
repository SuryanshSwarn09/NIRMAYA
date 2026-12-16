#!/usr/bin/env python3
"""Bootstrap a real Admin account from CLI args, env vars, or interactive prompt."""

import argparse
import asyncio
import getpass
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from app.core.security import get_password_hash
from app.db.session import AsyncSessionLocal
from app.models.enums import UserRole
from app.models.user import User


async def create_admin(email: str, name: str, password: str) -> None:
    norm_email = email.strip().lower()
    if len(password) < 8:
        raise SystemExit("Password must be at least 8 characters.")
    async with AsyncSessionLocal() as db:
        existing = (await db.execute(select(User).where(User.email == norm_email))).scalar_one_or_none()
        if existing:
            raise SystemExit(f"User already exists for {norm_email}")
        db.add(User(
            email=norm_email,
            full_name=name.strip(),
            role=UserRole.ADMIN,
            password_hash=get_password_hash(password),
            is_active=True,
            is_verified=True,
        ))
        await db.commit()
    print(f"Created admin account: {norm_email}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", default=os.getenv("ADMIN_EMAIL", ""))
    parser.add_argument("--name", default=os.getenv("ADMIN_NAME", "NIRMAYA Admin"))
    parser.add_argument("--password", default=os.getenv("ADMIN_PASSWORD", ""))
    args = parser.parse_args()

    email = args.email or input("Admin email: ").strip()
    password = args.password or getpass.getpass("Admin password (min 8 chars): ")
    if not email:
        raise SystemExit("Admin email is required.")
    asyncio.run(create_admin(email, args.name, password))


if __name__ == "__main__":
    main()
