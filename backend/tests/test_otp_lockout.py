from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest
from sqlalchemy import create_engine, update
from sqlalchemy.orm import Session

from app.auth import otp
from app.models import OtpCode


def test_wrong_guesses_accumulate_across_codes_and_lock_only_one_phone(monkeypatch):
    engine = create_engine("sqlite://")
    OtpCode.__table__.create(engine)
    phone = "+923001234567"
    other = "+923007654321"
    sender = Mock()
    monkeypatch.setattr(otp.settings, "otp_max_attempts", 5)
    with Session(engine) as db:
        for i in range(2):
            code = otp.request_code(db, phone, sender)
            db.commit()
            wrong = "000000" if code != "000000" else "111111"
            for _ in range(5):
                with pytest.raises(otp.OtpError, match="wrong code"):
                    otp.verify_code(db, phone, wrong)
                db.commit()
            # Simulate the next request arriving after the previous code expired.
            db.execute(
                update(OtpCode)
                .where(OtpCode.phone == phone)
                .values(expires_at=datetime.now(UTC) - timedelta(minutes=10 - i))
            )
            db.commit()
        code = otp.request_code(db, phone, sender)
        db.commit()
        with pytest.raises(otp.OtpError, match="temporarily locked"):
            otp.verify_code(db, phone, code)
        db.commit()
        other_code = otp.request_code(db, other, sender)
        otp.verify_code(db, other, other_code)
        db.commit()
        db.execute(
            update(OtpCode)
            .where(OtpCode.phone == phone, OtpCode.attempts > 0)
            .values(expires_at=datetime.now(UTC) - timedelta(hours=25))
        )
        db.commit()
        otp.verify_code(db, phone, code)


def test_successes_do_not_count_as_wrong_guesses(monkeypatch):
    engine = create_engine("sqlite://")
    OtpCode.__table__.create(engine)
    phone = "+923001234567"
    monkeypatch.setattr(otp.settings, "otp_daily_max_failures", 1)
    with Session(engine) as db:
        for _ in range(2):
            code = otp.request_code(db, phone, Mock())
            otp.verify_code(db, phone, code)
            db.commit()
        code = otp.request_code(db, phone, Mock())
        wrong = "000000" if code != "000000" else "111111"
        with pytest.raises(otp.OtpError, match="wrong code"):
            otp.verify_code(db, phone, wrong)
        db.commit()
        with pytest.raises(otp.OtpError, match="temporarily locked"):
            otp.verify_code(db, phone, code)
