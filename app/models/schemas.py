from pydantic import BaseModel, EmailStr
from typing import Optional
from enum import Enum

# ─── Enums ────────────────────────────────────────────────────────────────────

class RoleName(str, Enum):
    superadmin   = "superadmin"
    admin        = "admin"
    user         = "user"
    delivery_boy = "delivery_boy"

class MealStatus(str, Enum):
    pending       = "pending"
    qr_generated  = "qr_generated"
    delivered     = "delivered"
    cancelled     = "cancelled"

# ─── Auth ─────────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class LoginResponse(BaseModel):
    token: str
    userId: str
    roleName: str
    message: str

# ─── User ─────────────────────────────────────────────────────────────────────

class CreateUserRequest(BaseModel):
    firstName: str
    lastName: str
    email: EmailStr
    password: str
    phoneNo: str
    roleName: RoleName = RoleName.user   # defaults to "user" if not specified

class UpdateUserRequest(BaseModel):
    firstName: Optional[str] = None
    lastName:  Optional[str] = None
    phoneNo:   Optional[str] = None
    roleName:  Optional[RoleName] = None

class UserResponse(BaseModel):
    userId:        str
    firstName:     str
    lastName:      str
    email:         str
    phoneNo:       str
    roleName:      str
    recStartDate:  str
    recEndDate:    Optional[str] = None

# ─── Meal ─────────────────────────────────────────────────────────────────────

class MealRequestBody(BaseModel):
    mealId: str          # e.g. "meal_001" (Breakfast)
    mealDate: str        # e.g. "2025-04-16"