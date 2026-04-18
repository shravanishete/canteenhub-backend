import uuid
import bcrypt
from datetime import datetime
from firebase_admin import db
from fastapi import HTTPException

ROLES_REF = "canteenhub/roles"
USERS_REF = "canteenhub/users"

# ─── Role helpers ─────────────────────────────────────────────────────────────

def get_role_by_name(role_name: str) -> dict:
    """Find a role document by roleName. Raises 404 if not found."""
    roles = db.reference(ROLES_REF).get() or {}
    for role_id, role_data in roles.items():
        if role_data.get("roleName") == role_name:
            return role_data
    raise HTTPException(status_code=404, detail=f"Role '{role_name}' not found")

# ─── Password helpers ─────────────────────────────────────────────────────────

def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()

def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())

# ─── User CRUD ────────────────────────────────────────────────────────────────

def get_all_users() -> list:
    users = db.reference(USERS_REF).get() or {}
    result = []
    for uid, data in users.items():
        data.pop("passwordHash", None)      # never expose password
        result.append(data)
    return result

def get_user_by_id(user_id: str) -> dict:
    user = db.reference(f"{USERS_REF}/{user_id}").get()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.pop("passwordHash", None)
    return user

def get_user_by_email(email: str) -> dict | None:
    """Return raw user record (with hash) for auth purposes."""
    users = db.reference(USERS_REF).get() or {}
    for uid, data in users.items():
        if data.get("email") == email:
            return data
    return None

def create_user(data: dict, role_name: str, creator_role: str = None) -> dict:
    """
    Create a new user in Firebase.
    - Only superadmin can create admin accounts.
    - Anyone with admin/superadmin can create user/delivery_boy accounts.
    """
    # ── SuperAdmin-only guard ──────────────────────────────────────────────────
    if role_name == "superadmin":
        raise HTTPException(status_code=403, detail="Cannot create another superadmin")

    if role_name == "admin" and creator_role != "superadmin":
        raise HTTPException(
            status_code=403,
            detail="Only superadmin can create admin accounts"
        )

    # ── Duplicate email check ─────────────────────────────────────────────────
    if get_user_by_email(data["email"]):
        raise HTTPException(status_code=409, detail="Email already registered")

    role    = get_role_by_name(role_name)
    user_id = f"user_{uuid.uuid4().hex[:8]}"

    user_record = {
        "userId":       user_id,
        "firstName":    data["firstName"],
        "lastName":     data["lastName"],
        "email":        data["email"],
        "passwordHash": hash_password(data["password"]),
        "phoneNo":      data["phoneNo"],
        "roleId":       role["roleId"],
        "roleName":     role_name,
        "recStartDate": datetime.utcnow().strftime("%Y-%m-%d"),
        "recEndDate":   None,
    }

    db.reference(f"{USERS_REF}/{user_id}").set(user_record)

    response = dict(user_record)
    response.pop("passwordHash")
    return response

def update_user(user_id: str, updates: dict, current_user: dict) -> dict:
    """
    Update allowed fields.
    - Users can only update themselves.
    - Admins can update user/delivery_boy accounts.
    - SuperAdmin can update anyone.
    - Nobody can change a user's role to superadmin.
    """
    existing = db.reference(f"{USERS_REF}/{user_id}").get()
    if not existing:
        raise HTTPException(status_code=404, detail="User not found")

    caller_role = current_user.get("roleName")
    caller_id   = current_user.get("sub")

    # Permission matrix
    if caller_role == "user" and caller_id != user_id:
        raise HTTPException(status_code=403, detail="Users can only update their own profile")

    if caller_role == "admin":
        if existing.get("roleName") in ("admin", "superadmin"):
            raise HTTPException(status_code=403, detail="Admins cannot modify other admins")

    # Block role escalation to superadmin
    if updates.get("roleName") == "superadmin":
        raise HTTPException(status_code=403, detail="Cannot assign superadmin role")

    # If role is changing, resolve new roleId
    if "roleName" in updates:
        new_role = get_role_by_name(updates["roleName"])
        updates["roleId"] = new_role["roleId"]

    db.reference(f"{USERS_REF}/{user_id}").update(updates)

    updated = db.reference(f"{USERS_REF}/{user_id}").get()
    updated.pop("passwordHash", None)
    return updated

def delete_user(user_id: str, current_user: dict) -> dict:
    """
    Soft delete — sets recEndDate.
    - SuperAdmin can delete anyone (except themselves).
    - Admin can delete user/delivery_boy only.
    """
    existing = db.reference(f"{USERS_REF}/{user_id}").get()
    if not existing:
        raise HTTPException(status_code=404, detail="User not found")

    caller_role = current_user.get("roleName")
    caller_id   = current_user.get("sub")

    if caller_id == user_id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")

    if caller_role == "admin":
        if existing.get("roleName") in ("admin", "superadmin"):
            raise HTTPException(status_code=403, detail="Admins cannot delete other admins")

    db.reference(f"{USERS_REF}/{user_id}").update({
        "recEndDate": datetime.utcnow().strftime("%Y-%m-%d")
    })
    return {"message": f"User {user_id} has been deactivated"}