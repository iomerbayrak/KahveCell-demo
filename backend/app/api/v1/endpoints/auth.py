import json
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models import Shop, User
from app.models.auth import OtpChallenge
from app.models.enums import UserRole
from app.schemas.auth import (
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
    VerifyOtpRequest,
    LoginRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer = HTTPBearer(auto_error=False)


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${digest.hex()}"


def _check_password(password: str, encoded: str | None) -> bool:
    if not encoded or not encoded.startswith("scrypt$"):
        return False
    _, salt_hex, digest_hex = encoded.split("$", 2)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1)
    return hmac.compare_digest(digest.hex(), digest_hex)


def _claims(user: User, token_type: str, expires: timedelta) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "sub": user.id,
        "phone_number": user.phone_number,
        "role": user.role,
        "type": token_type,
        "iat": now,
        "exp": now + expires,
    }


def _token_pair(user: User) -> dict:
    access = jwt.encode(
        _claims(user, "access", timedelta(minutes=settings.access_token_expire_minutes)),
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    refresh = jwt.encode(
        _claims(user, "refresh", timedelta(days=settings.refresh_token_expire_days)),
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "expires_in": settings.access_token_expire_minutes * 60,
        "user": _user_response(user),
    }


def _preferences(user: User) -> dict | None:
    return json.loads(user.preferences) if user.preferences else None


def _user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id, phone_number=user.phone_number, full_name=user.full_name,
        email=user.email, role=user.role, preferences=_preferences(user),
        is_profile_completed=user.is_profile_completed,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise HTTPException(status_code=401, detail="Bearer token gerekli.")
    try:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        if payload.get("type") != "access" or not payload.get("sub"):
            raise JWTError
    except JWTError as exc:
        raise HTTPException(status_code=401, detail="Geçersiz veya süresi dolmuş access token.") from exc
    user = db.get(User, payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="Kullanıcı bulunamadı.")
    return user


def require_roles(*roles: UserRole):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in {role.value for role in roles}:
            raise HTTPException(status_code=403, detail="Bu işlem için yetkiniz yok.")
        return user

    return dependency


@router.post("/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.phone_number == payload.phone_number).first()
    if not user:
        user = User(
            phone_number=payload.phone_number,
            full_name=payload.full_name or "",
            email=str(payload.email) if payload.email else None,
            password_hash=_hash_password(payload.password) if payload.password else None,
            role=UserRole.CUSTOMER.value,
            is_profile_completed=bool(payload.full_name),
        )
        db.add(user)
        db.flush()
    elif payload.full_name:
        user.full_name = payload.full_name
        user.email = str(payload.email) if payload.email else user.email
    if payload.password:
        user.password_hash = _hash_password(payload.password)
    challenge = OtpChallenge(
        phone_number=payload.phone_number,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.otp_expire_minutes),
    )
    db.add(challenge)
    db.commit()
    return {
        "success": True,
        "data": {
            "challenge_id": challenge.id,
            "phone_number": payload.phone_number,
            "message": "SMS OTP gönderildi.",
            "simulation_otp": "1234",
            "expires_in": settings.otp_expire_minutes * 60,
        },
        "error": None,
    }


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.phone_number == payload.phone_number).first()
    if not user or not _check_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="GSM numarası veya şifre hatalı.")
    return _token_pair(user)


@router.post("/register-shop-owner", include_in_schema=True)
def register_shop_owner(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Create a SHOP_OWNER for local/demo testing; real deployments should provision this role administratively."""
    user = db.query(User).filter(User.phone_number == payload.phone_number).first()
    if user and user.role != UserRole.SHOP_OWNER.value:
        raise HTTPException(status_code=409, detail="Bu GSM zaten müşteri hesabı olarak kayıtlı.")
    if not user:
        user = User(
            phone_number=payload.phone_number, full_name=payload.full_name or "Dükkan Sahibi",
            email=str(payload.email) if payload.email else None,
            role=UserRole.SHOP_OWNER.value, is_profile_completed=bool(payload.full_name),
            password_hash=_hash_password(payload.password) if payload.password else None,
        )
        db.add(user)
        db.flush()
    elif payload.password:
        user.password_hash = _hash_password(payload.password)
    # Local case demo convenience: attach unassigned seeded shops to the demo owner.
    db.query(Shop).filter(Shop.owner_id.is_(None)).update({Shop.owner_id: user.id}, synchronize_session=False)
    challenge = OtpChallenge(
        phone_number=payload.phone_number,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.otp_expire_minutes),
    )
    db.add(challenge)
    db.commit()
    return {"success": True, "data": {"challenge_id": challenge.id, "phone_number": payload.phone_number, "message": "Dükkan sahibi için SMS OTP gönderildi.", "simulation_otp": "1234"}, "error": None}


@router.post("/verify-otp", response_model=TokenResponse)
def verify_otp(payload: VerifyOtpRequest, db: Session = Depends(get_db)):
    challenge = (
        db.query(OtpChallenge)
        .filter(OtpChallenge.phone_number == payload.phone_number, OtpChallenge.consumed.is_(False))
        .order_by(OtpChallenge.created_at.desc())
        .first()
    )
    expires_at = challenge.expires_at.replace(tzinfo=timezone.utc) if challenge and challenge.expires_at.tzinfo is None else (challenge.expires_at if challenge else None)
    if not challenge or expires_at < datetime.now(timezone.utc) or payload.otp != "1234":
        raise HTTPException(status_code=400, detail="OTP hatalı veya süresi dolmuş.")
    user = db.query(User).filter(User.phone_number == payload.phone_number).first()
    if not user:
        raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı.")
    if payload.full_name:
        user.full_name = payload.full_name
    if payload.email:
        user.email = str(payload.email)
    user.is_profile_completed = bool(user.full_name.strip())
    challenge.consumed = True
    db.commit()
    db.refresh(user)
    result = _token_pair(user)
    return result


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        claims = jwt.decode(payload.refresh_token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        if claims.get("type") != "refresh" or not claims.get("sub"):
            raise JWTError
    except JWTError as exc:
        raise HTTPException(status_code=401, detail="Geçersiz veya süresi dolmuş refresh token.") from exc
    user = db.get(User, claims["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="Kullanıcı bulunamadı.")
    return _token_pair(user)


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return _user_response(user)


@router.patch("/me", response_model=UserResponse)
def update_me(payload: ProfileUpdateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.email is not None:
        user.email = str(payload.email)
    if payload.preferences is not None:
        user.preferences = json.dumps(payload.preferences, ensure_ascii=False)
    user.is_profile_completed = bool(user.full_name.strip())
    db.commit()
    db.refresh(user)
    return _user_response(user)
