"""
seed_firebase.py
────────────────
Run this ONCE to populate Firebase with:
  • roles (superadmin, admin, user, delivery_boy)
  • permissions + role_permissions
  • meal_time_slots (Breakfast, Lunch, Dinner)
  • a default superadmin account

Usage:
    python scripts/seed_firebase.py

Requires:
    FIREBASE_CREDENTIALS_PATH and FIREBASE_DATABASE_URL in .env (or set as env vars)
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
load_dotenv()

import firebase_admin
from firebase_admin import credentials, db
import bcrypt
from datetime import datetime

# ── Init Firebase ──────────────────────────────────────────────────────────────
cred = credentials.Certificate(os.getenv("FIREBASE_CREDENTIALS_PATH", "serviceAccountKey.json"))
firebase_admin.initialize_app(cred, {"databaseURL": os.getenv("FIREBASE_DATABASE_URL")})

TODAY = datetime.utcnow().strftime("%Y-%m-%d")

def hash_pw(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()

# ── 1. Roles ───────────────────────────────────────────────────────────────────
roles = {
    "role_001": {"roleId": "role_001", "roleName": "superadmin",   "recStartDate": TODAY, "recEndDate": None},
    "role_002": {"roleId": "role_002", "roleName": "admin",        "recStartDate": TODAY, "recEndDate": None},
    "role_003": {"roleId": "role_003", "roleName": "user",         "recStartDate": TODAY, "recEndDate": None},
    "role_004": {"roleId": "role_004", "roleName": "delivery_boy", "recStartDate": TODAY, "recEndDate": None},
}
db.reference("canteenhub/roles").set(roles)
print("✓ Roles seeded")

# ── 2. Permissions ─────────────────────────────────────────────────────────────
permissions = {
    "perm_001": {"permissionId": "perm_001", "permissionName": "view_all_orders",     "recStartDate": TODAY, "recEndDate": None},
    "perm_002": {"permissionId": "perm_002", "permissionName": "place_meal_request",  "recStartDate": TODAY, "recEndDate": None},
    "perm_003": {"permissionId": "perm_003", "permissionName": "scan_qr_code",        "recStartDate": TODAY, "recEndDate": None},
    "perm_004": {"permissionId": "perm_004", "permissionName": "manage_users",        "recStartDate": TODAY, "recEndDate": None},
    "perm_005": {"permissionId": "perm_005", "permissionName": "manage_meal_slots",   "recStartDate": TODAY, "recEndDate": None},
}
db.reference("canteenhub/permissions").set(permissions)
print("✓ Permissions seeded")

# ── 3. Role–Permission mapping ─────────────────────────────────────────────────
role_permissions = {
    "rp_001": {"rolePermId": "rp_001", "roleId": "role_001", "permissionId": "perm_001", "recStartDate": TODAY, "recEndDate": None},
    "rp_002": {"rolePermId": "rp_002", "roleId": "role_001", "permissionId": "perm_004", "recStartDate": TODAY, "recEndDate": None},
    "rp_003": {"rolePermId": "rp_003", "roleId": "role_001", "permissionId": "perm_005", "recStartDate": TODAY, "recEndDate": None},
    "rp_004": {"rolePermId": "rp_004", "roleId": "role_002", "permissionId": "perm_001", "recStartDate": TODAY, "recEndDate": None},
    "rp_005": {"rolePermId": "rp_005", "roleId": "role_002", "permissionId": "perm_004", "recStartDate": TODAY, "recEndDate": None},
    "rp_006": {"rolePermId": "rp_006", "roleId": "role_003", "permissionId": "perm_002", "recStartDate": TODAY, "recEndDate": None},
    "rp_007": {"rolePermId": "rp_007", "roleId": "role_004", "permissionId": "perm_003", "recStartDate": TODAY, "recEndDate": None},
}
db.reference("canteenhub/role_permissions").set(role_permissions)
print("✓ Role-permissions seeded")

# ── 4. Meal time slots ─────────────────────────────────────────────────────────
meal_time_slots = {
    "meal_001": {"mealId": "meal_001", "mealName": "Breakfast", "mealTime": "08:00", "recStartDate": TODAY, "recEndDate": None},
    "meal_002": {"mealId": "meal_002", "mealName": "Lunch",     "mealTime": "13:00", "recStartDate": TODAY, "recEndDate": None},
    "meal_003": {"mealId": "meal_003", "mealName": "Dinner",    "mealTime": "20:00", "recStartDate": TODAY, "recEndDate": None},
}
db.reference("canteenhub/meal_time_slots").set(meal_time_slots)
print("✓ Meal time slots seeded")

# ── 5. Default SuperAdmin ──────────────────────────────────────────────────────
# ⚠️  Change this password immediately after first login!
superadmin = {
    "userId":       "user_superadmin",
    "firstName":    "Super",
    "lastName":     "Admin",
    "email":        "superadmin@canteenhub.com",
    "passwordHash": hash_pw("SuperAdmin@123"),
    "phoneNo":      "9999999999",
    "roleId":       "role_001",
    "roleName":     "superadmin",
    "recStartDate": TODAY,
    "recEndDate":   None,
}
db.reference("canteenhub/users/user_superadmin").set(superadmin)
print("✓ SuperAdmin seeded")
print()
print("═" * 45)
print("  SuperAdmin credentials:")
print("  Email    : superadmin@canteenhub.com")
print("  Password : SuperAdmin@123")
print("  ⚠️  Change password after first login!")
print("═" * 45)