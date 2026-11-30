from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import otp
from app.auth.deps import current_user, require_roles
from app.auth.tokens import issue_token
from app.config import settings
from app.db import get_db
from app.models import Guardian, User
from app.schemas.auth import (
    OtpRequestOut,
    OtpVerifyIn,
    PhoneIn,
    StaffUserIn,
    TokenOut,
    UserOut,
)

router = APIRouter(tags=["auth"])


@router.post("/auth/otp/request", response_model=OtpRequestOut)
def request_otp(body: PhoneIn, db: Session = Depends(get_db)) -> OtpRequestOut:
    try:
        sender = otp.get_sms_sender()
        code = otp.request_code(db, body.phone, sender)
    except otp.TooManyRequests as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except otp.OtpError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    db.commit()
    # The response is the same whether or not the phone has an account, so this endpoint
    # can't be used to find out who is registered.
    return OtpRequestOut(sent=True, dev_code=code if settings.is_development else None)


@router.post("/auth/otp/verify", response_model=TokenOut)
def verify_otp(body: OtpVerifyIn, db: Session = Depends(get_db)) -> TokenOut:
    try:
        otp.verify_code(db, body.phone, body.code)
    except otp.OtpError as exc:
        db.commit()  # keep the attempt count
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    user = db.scalar(select(User).where(User.phone == body.phone))
    if user is None:
        # Unknown phone = a parent signing up. Staff accounts only come from POST /users.
        # A guardian onboarded before login existed is linked by phone.
        guardian = db.scalar(select(Guardian).where(Guardian.phone == body.phone))
        user = User(
            role="guardian",
            phone=body.phone,
            name=guardian.name if guardian else None,
            guardian_id=guardian.id if guardian else None,
        )
        db.add(user)
    elif not user.is_active:
        db.commit()
        raise HTTPException(status_code=401, detail="account not active")
    db.commit()
    db.refresh(user)
    return TokenOut(access_token=issue_token(user.id), user_id=user.id, role=user.role)


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)) -> UserOut:
    return UserOut.model_validate(user)


@router.post(
    "/users",
    response_model=UserOut,
    status_code=201,
    dependencies=[Depends(require_roles("admin"))],
)
def create_staff_user(body: StaffUserIn, db: Session = Depends(get_db)) -> UserOut:
    if db.scalar(select(User).where(User.phone == body.phone)) is not None:
        raise HTTPException(status_code=409, detail="a user with this phone already exists")
    user = User(role=body.role, phone=body.phone, name=body.name)
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)
