
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.notification import AuditLog, AuditAction
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    RegisterResponse,
    LoginResponse,
    UserResponse,
    TokenRefresh,
    PasswordChange,
    UserUpdate,
    UserCreateAdmin,
    FailedLoginResponse,
)
from app.services.auth import (
    get_current_user,
    require_roles,
    refresh_access_token,
    _check_rate_limit,
    _record_failed_attempt,
    _clear_failed_attempts,
    _get_client_ip,
    _create_audit_log,
)
from app.services.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):
    email = str(user_data.email).lower()

    # Check whether the email is already registered
    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered."
        )

    # Create a new employee account
    new_user = User(
        name=user_data.name.strip(),
        email=email,
        password_hash=hash_password(user_data.password),
        role="employee"
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "User registered successfully."
    }


@router.post(
    "/login",
    response_model=LoginResponse
)
def login_user(
    request: Request,
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    email = str(user_data.email).lower()
    ip = _get_client_ip(request)

    # Check rate limit
    allowed, attempts_remaining, locked_until = _check_rate_limit(ip, email)
    if not allowed:
        _create_audit_log(
            db, None, AuditAction.LOGIN_FAILED,
            resource_type="user", resource_id=None,
            ip_address=ip, user_agent=request.headers.get("User-Agent"),
            success=False, error_message="Rate limited"
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "detail": "Too many failed login attempts. Please try again later.",
                "attempts_remaining": 0,
                "locked_until": locked_until.isoformat() if locked_until else None
            }
        )

    user = db.query(User).filter(
        User.email == email
    ).first()

    # Use the same error for unknown email and incorrect password
    if not user or not verify_password(
        user_data.password,
        user.password_hash
    ):
        _record_failed_attempt(ip, email)
        _create_audit_log(
            db, user.id if user else None, AuditAction.LOGIN_FAILED,
            resource_type="user", resource_id=user.id if user else None,
            ip_address=ip, user_agent=request.headers.get("User-Agent"),
            success=False, error_message="Invalid credentials"
        )
        allowed, attempts_remaining, locked_until = _check_rate_limit(ip, email)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "detail": "Invalid email or password.",
                "attempts_remaining": attempts_remaining,
                "locked_until": locked_until.isoformat() if locked_until else None
            }
        )

    if not user.is_active:
        _create_audit_log(
            db, user.id, AuditAction.LOGIN_FAILED,
            resource_type="user", resource_id=user.id,
            ip_address=ip, user_agent=request.headers.get("User-Agent"),
            success=False, error_message="Account deactivated"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated."
        )

    _clear_failed_attempts(ip, email)

    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)

    # Update last login
    user.last_login = datetime.now(timezone.utc)
    db.commit()

    _create_audit_log(
        db, user.id, AuditAction.LOGIN,
        resource_type="user", resource_id=user.id,
        ip_address=ip, user_agent=request.headers.get("User-Agent"),
        success=True
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "refresh_token": refresh_token,
        "user": UserResponse.model_validate(user)
    }


@router.post("/refresh")
def refresh_token(
    request: Request,
    token_data: TokenRefresh,
    db: Session = Depends(get_db)
):
    ip = _get_client_ip(request)
    try:
        new_access, new_refresh = refresh_access_token(
            token_data.refresh_token, db, request
        )
        _create_audit_log(
            db, None, AuditAction.LOGIN,
            resource_type="token", resource_id=None,
            ip_address=ip, user_agent=request.headers.get("User-Agent"),
            success=True
        )
        return {
            "access_token": new_access,
            "token_type": "bearer",
            "refresh_token": new_refresh
        }
    except HTTPException as e:
        _create_audit_log(
            db, None, AuditAction.LOGIN_FAILED,
            resource_type="token", resource_id=None,
            ip_address=ip, user_agent=request.headers.get("User-Agent"),
            success=False, error_message=str(e.detail)
        )
        raise


@router.get("/me", response_model=UserResponse)
def get_logged_in_user(
    current_user: User = Depends(get_current_user)
):
    return UserResponse.model_validate(current_user)


@router.patch("/me", response_model=UserResponse)
def update_profile(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Users can update their own name
    if user_data.name is not None:
        current_user.name = user_data.name.strip()
    
    if user_data.email is not None:
        # Check if email is already taken by another user
        existing = db.query(User).filter(
            User.email == str(user_data.email).lower(),
            User.id != current_user.id
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email is already in use."
            )
        current_user.email = str(user_data.email).lower()

    db.commit()
    db.refresh(current_user)
    return UserResponse.model_validate(current_user)


@router.post("/change-password")
def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not verify_password(password_data.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect."
        )

    current_user.password_hash = hash_password(password_data.new_password)
    db.commit()

    return {"message": "Password changed successfully."}


# Admin-only user management endpoints
@router.get("/users", response_model=list[UserResponse])
def list_users(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50
):
    users = db.query(User).offset(skip).limit(limit).all()
    return [UserResponse.model_validate(u) for u in users]


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user_admin(
    user_data: UserCreateAdmin,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    email = str(user_data.email).lower()

    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered."
        )

    new_user = User(
        name=user_data.name.strip(),
        email=email,
        password_hash=hash_password(user_data.password),
        role=user_data.role,
        department_id=user_data.department_id,
        team_id=user_data.team_id,
        is_active=True
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    _create_audit_log(
        db, current_user.id, AuditAction.CREATE,
        resource_type="user", resource_id=new_user.id,
        new_values=f"role={user_data.role}, department_id={user_data.department_id}"
    )

    return UserResponse.model_validate(new_user)


@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user_admin(
    user_id: int,
    user_data: UserUpdate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot modify your own account via admin endpoint."
        )

    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )

    old_values = f"role={target_user.role}, is_active={target_user.is_active}, department_id={target_user.department_id}, team_id={target_user.team_id}"

    if user_data.name is not None:
        target_user.name = user_data.name.strip()
    if user_data.email is not None:
        email = str(user_data.email).lower()
        existing = db.query(User).filter(User.email == email, User.id != user_id).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email is already in use."
            )
        target_user.email = email
    if user_data.role is not None:
        target_user.role = user_data.role
    if user_data.department_id is not None:
        target_user.department_id = user_data.department_id
    if user_data.team_id is not None:
        target_user.team_id = user_data.team_id
    if user_data.is_active is not None:
        target_user.is_active = user_data.is_active

    db.commit()
    db.refresh(target_user)

    new_values = f"role={target_user.role}, is_active={target_user.is_active}, department_id={target_user.department_id}, team_id={target_user.team_id}"
    _create_audit_log(
        db, current_user.id, AuditAction.ROLE_CHANGE if user_data.role else AuditAction.UPDATE,
        resource_type="user", resource_id=user_id,
        old_values=old_values, new_values=new_values
    )

    return UserResponse.model_validate(target_user)


@router.post("/users/{user_id}/activate")
def activate_user(
    user_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account."
        )

    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )

    target_user.is_active = True
    db.commit()

    _create_audit_log(
        db, current_user.id, AuditAction.USER_ACTIVATE,
        resource_type="user", resource_id=user_id
    )

    return {"message": "User activated successfully."}


@router.post("/users/{user_id}/deactivate")
def deactivate_user(
    user_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account."
        )

    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )

    target_user.is_active = False
    db.commit()

    _create_audit_log(
        db, current_user.id, AuditAction.USER_DEACTIVATE,
        resource_type="user", resource_id=user_id
    )

    return {"message": "User deactivated successfully."}


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account."
        )

    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )

    db.delete(target_user)
    db.commit()

    _create_audit_log(
        db, current_user.id, AuditAction.DELETE,
        resource_type="user", resource_id=user_id
    )

    return {"message": "User deleted successfully."}


@router.post("/logout")
def logout(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # In production, add refresh token JTI to blocklist
    return {"message": "Logged out successfully."}