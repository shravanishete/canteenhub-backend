import jwt
import os
from datetime import datetime, timedelta
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "canteenhub_super_secret_change_in_production")
ALGORITHM  = "HS256"
TOKEN_EXPIRE_HOURS = 24

security = HTTPBearer()

# ─── Token helpers ────────────────────────────────────────────────────────────

def create_access_token(userId: str, roleName: str) -> str:
    payload = {
        "sub":      userId,
        "roleName": roleName,
        "exp":      datetime.utcnow() + timedelta(hours=TOKEN_EXPIRE_HOURS),
        "iat":      datetime.utcnow(),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ─── Dependencies ─────────────────────────────────────────────────────────────

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Extract and validate JWT from Bearer header. Returns token payload."""
    return decode_token(credentials.credentials)

def require_role(*allowed_roles: str):
    """Dependency factory — restrict an endpoint to specific roles."""
    def checker(current_user: dict = Depends(get_current_user)):
        if current_user.get("roleName") not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role(s): {', '.join(allowed_roles)}"
            )
        return current_user
    return checker