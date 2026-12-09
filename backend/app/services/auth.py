
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.user import User
from app.models.notification import AuditLog, AuditAction
from app.services.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)


bearer_scheme = HTTPBearer()

# In-memory rate limiting (use Redis in production)
_failed_attempts = {}


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _check_rate_limit(ip: str, email: str) -> tuple[bool, int, datetime | None]:
    key = f"{ip}:{email}"
    now = datetime.now(timezone.utc)
    
    if key not in _failed_attempts:
        return True, 5, None
    
    attempts = _failed_attempts[key]
    # Clean old attempts (older than 15 minutes)
    attempts = [a for a in attempts if now - a < timedelta(minutes=15)]
    
    if len(attempts) >= 5:
        locked_until = min(attempts) + timedelta(minutes=15)
        return False, 0, locked_until
    
    return True, 5 - len(attempts), None


def _record_failed_attempt(ip: str, email: str):
    key = f"{ip}:{email}"
    now = datetime.now(timezone.utc)
    if key not in _failed_attempts:
        _failed_attempts[key] = []
    _failed_attempts[key].append(now)


def _clear_failed_attempts(ip: str, email: str):
    key = f"{ip}:{email}"
    if key in _failed_attempts:
        del _failed_attempts[key]


def _create_audit_log(
    db: Session,
    user_id: int | None,
    action: AuditAction,
    resource_type: str | None = None,
    resource_id: int | None = None,
    old_values: str | None = None,
    new_values: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    success: bool = True,
    error_message: str | None = None
):
    try:
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            error_message=error_message
        )
        db.add(audit_log)
        db.commit()
    except Exception:
        db.rollback()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )

        user_id = payload.get("sub")
        token_type = payload.get("type")

        if user_id is None or token_type != "access":
            raise credentials_exception

        user_id = int(user_id)

    except (JWTError, ValueError, TypeError):
        raise credentials_exception

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated."
        )

    return user


def require_roles(*allowed_roles):
    def role_checker(
        current_user: User = Depends(get_current_user)
    ):
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource."
            )

        return current_user

    return role_checker


def refresh_access_token(
    refresh_token: str,
    db: Session,
    request: Request
) -> tuple[str, str]:
    """Validate refresh token and return new access + refresh tokens."""
    try:
        payload = decode_token(refresh_token)
        
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type."
            )
        
        user_id = int(payload.get("sub"))
        jti = payload.get("jti")
        
    except (JWTError, ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate refresh token."
        )

    user = db.query(User).filter(User.id == user_id).first()
    
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or deactivated."
        )

    # In production, check if refresh token is revoked (using JTI in a blocklist)
    
    new_access = create_access_token(user_id)
    new_refresh = create_refresh_token(user_id)
    
    return new_access, new_refresh
