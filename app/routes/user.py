from fastapi import APIRouter, Depends
from app.models.schemas import CreateUserRequest, UpdateUserRequest
from app.services.user_service import (
    get_all_users, get_user_by_id,
    create_user, update_user, delete_user
)
from app.middleware.auth_middleware import get_current_user, require_role

router = APIRouter()
print("USER ROUTER FILE LOADED")
# ─── GET all users ─────────────────────────────────────────────────────────────


@router.get("/profile")
def profile(user=Depends(get_current_user)):
    return {"user": user}

@router.get("/")
def list_users(current_user=Depends(require_role("superadmin","admin"))):
    return get_all_users()

def list_users(
    current_user: dict = Depends(require_role("superadmin", "admin"))
):
    """
    Get all users.
    Access: superadmin, admin
    """
    return get_all_users()

# ─── GET single user ───────────────────────────────────────────────────────────
@router.get("/{user_id}")
def get_user(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get a user by ID.
    Access: own profile (any role), or admin/superadmin for any user
    """
    caller_role = current_user.get("roleName")
    caller_id   = current_user.get("sub")

    if caller_role not in ("admin", "superadmin") and caller_id != user_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Access denied")

    return get_user_by_id(user_id)

# ─── POST create user ──────────────────────────────────────────────────────────
@router.post("/", status_code=201)
def create_new_user(
    body: CreateUserRequest,
    current_user: dict = Depends(require_role("superadmin", "admin"))
):
    """
    Create a new user.

    Role rules:
    - superadmin  → can create admin, user, delivery_boy
    - admin       → can create user, delivery_boy only (NOT admin)
    """
    return create_user(
        data=body.dict(),
        role_name=body.roleName.value,
        creator_role=current_user.get("roleName")
    )

# ─── PATCH update user ─────────────────────────────────────────────────────────
@router.patch("/{user_id}")
def update_existing_user(
    user_id: str,
    body: UpdateUserRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Update a user's profile fields.

    Role rules:
    - user        → own profile only (no role change)
    - admin       → user/delivery_boy accounts only
    - superadmin  → anyone
    """
    updates = {k: v for k, v in body.dict().items() if v is not None}
    # Convert enum to string if present
    if "roleName" in updates and hasattr(updates["roleName"], "value"):
        updates["roleName"] = updates["roleName"].value
    return update_user(user_id, updates, current_user)

# ─── DELETE user (soft delete) ────────────────────────────────────────────────
@router.delete("/{user_id}")
def deactivate_user(
    user_id: str,
    current_user: dict = Depends(require_role("superadmin", "admin"))
):
    """
    Soft-delete a user (sets recEndDate).

    Role rules:
    - admin       → can deactivate user/delivery_boy only
    - superadmin  → can deactivate anyone except themselves
    """
    return delete_user(user_id, current_user)