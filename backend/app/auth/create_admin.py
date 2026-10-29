"""Create the first admin account (POST /users needs an admin to already exist).

Usage: python -m app.auth.create_admin <phone> <name>
The admin then signs in with a phone OTP like everyone else.
"""

import sys

from sqlalchemy import select

from app.db import SessionLocal
from app.models import User
from app.onboarding.validation import normalize_phone


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    phone, name = normalize_phone(argv[0]), argv[1]
    db = SessionLocal()
    try:
        if db.scalar(select(User).where(User.phone == phone)) is not None:
            print(f"a user with phone {phone} already exists")
            return 1
        user = User(role="admin", phone=phone, name=name)
        db.add(user)
        db.commit()
        print(f"created admin {user.id} ({phone})")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
