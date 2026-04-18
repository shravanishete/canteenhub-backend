from fastapi import APIRouter, HTTPException
from app.models.schemas import LoginRequest, LoginResponse
from app.services.user_service import get_user_by_email, verify_password
from app.middleware.auth_middleware import create_access_token

router = APIRouter()


@router.get("/test-token")
def test_token():
    token = create_access_token(userId="1", roleName="admin")
    return {"token": token}

@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest):
    
    user = get_user_by_email(body.email)

    if not user or not verify_password(body.password, user.get("passwordHash", "")):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if user.get("recEndDate"):
        raise HTTPException(status_code=403, detail="Account has been deactivated")

    token = create_access_token(
        userId=user["userId"],
        roleName=user["roleName"]
    )

    return LoginResponse(
        token=token,
        userId=user["userId"],
        roleName=user["roleName"],
        message="Login successful"
    )