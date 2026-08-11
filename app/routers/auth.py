from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_token, decode_token, hash_password, verify_password
from app.dependencies.auth import get_current_user
from app.models.auth import User, UserRole
from app.repositories.user import UserRepository
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdate,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    repo = UserRepository(db)
    if repo.by_email(str(data.email)):
        raise HTTPException(409, "Email already registered")
    if data.role == UserRole.admin:
        raise HTTPException(403, "Admin registration is not public")
    return repo.add(
        User(
            full_name=data.full_name,
            email=str(data.email).lower(),
            phone=data.phone,
            password_hash=hash_password(data.password),
            role=data.role,
        )
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    openapi_extra={
        "requestBody": {
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "required": ["email", "password"],
                        "properties": {
                            "email": {"type": "string", "format": "email"},
                            "password": {"type": "string", "format": "password"},
                        },
                    }
                },
                "application/x-www-form-urlencoded": {
                    "schema": {
                        "type": "object",
                        "required": ["username", "password"],
                        "properties": {
                            "username": {
                                "type": "string",
                                "format": "email",
                                "description": "User email address",
                            },
                            "password": {"type": "string", "format": "password"},
                        },
                    }
                },
            },
            "required": True,
        }
    },
)
async def login(request: Request, db: Session = Depends(get_db)):
    content_type = request.headers.get("content-type", "")
    if (
        "application/x-www-form-urlencoded" in content_type
        or "multipart/form-data" in content_type
    ):
        form = await request.form()
        email = str(form.get("username") or form.get("email") or "")
        password = str(form.get("password") or "")
    else:
        payload = await request.json()
        data = LoginRequest.model_validate(payload)
        email = str(data.email)
        password = data.password
    user = UserRepository(db).by_email(email)
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(
            401, "Incorrect email or password", headers={"WWW-Authenticate": "Bearer"}
        )
    return TokenResponse(
        access_token=create_token(user.id, user.role.value),
        refresh_token=create_token(user.id, user.role.value, "refresh"),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(data: RefreshTokenRequest, db: Session = Depends(get_db)):
    payload = decode_token(data.refresh_token, "refresh")
    user = db.get(User, int(payload["sub"])) if payload and payload.get("sub") else None
    if not user or not user.is_active or user.is_deleted:
        raise HTTPException(401, "Could not validate credentials")
    return TokenResponse(
        access_token=create_token(user.id, user.role.value),
        refresh_token=create_token(user.id, user.role.value, "refresh"),
    )


@router.get("/profile", response_model=UserOut)
def profile(user: User = Depends(get_current_user)):
    return user


@router.put("/profile", response_model=UserOut)
def update_profile(
    data: ProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    for k, v in data.model_dump(exclude_none=True).items():
        setattr(user, k, v)
    db.commit()
    db.refresh(user)
    return user


@router.put("/change-password")
def change_password(
    data: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect")
    user.password_hash = hash_password(data.new_password)
    db.commit()
    return {"message": "Password changed successfully"}
