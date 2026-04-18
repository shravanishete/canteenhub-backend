from fastapi import APIRouter, Depends
from app.models.schemas import MealRequestBody
from app.middleware.auth_middleware import get_current_user, require_role
from firebase_admin import db
from datetime import datetime, timedelta
import uuid

router = APIRouter()

DAILY_MEAL_REF = "canteenhub/daily_meal"
QR_REF         = "canteenhub/qr_codes"
QR_EXPIRY_MINS = 90   # QR valid for 90 minutes

# ─── Place meal request ────────────────────────────────────────────────────────
@router.post("/request", status_code=201)
def place_meal_request(
    body: MealRequestBody,
    current_user: dict = Depends(require_role("user"))
):
    """
    User places a meal request → saved as 'pending'.
    A QR code is immediately generated and returned.
    """
    user_id       = current_user.get("sub")
    daily_meal_id = f"dm_{uuid.uuid4().hex[:8]}"
    qr_id         = f"qr_{uuid.uuid4().hex[:8]}"
    now           = datetime.utcnow()

    # Save daily_meal
    meal_record = {
        "dailyMealId":  daily_meal_id,
        "userId":       user_id,
        "mealId":       body.mealId,
        "mealDate":     body.mealDate,
        "status":       "qr_generated",
        "requestTime":  now.isoformat() + "Z",
        "recStartDate": now.strftime("%Y-%m-%d"),
        "recEndDate":   None,
    }
    db.reference(f"{DAILY_MEAL_REF}/{daily_meal_id}").set(meal_record)

    # Generate QR code record
    expires_at = now + timedelta(minutes=QR_EXPIRY_MINS)
    qr_record = {
        "qrId":                qr_id,
        "dailyMealId":         daily_meal_id,
        "userId":              user_id,
        "generatedAt":         now.isoformat() + "Z",
        "expiresAt":           expires_at.isoformat() + "Z",
        "expiryDurationMinutes": QR_EXPIRY_MINS,
        "scannedBy":           None,
        "scannedAt":           None,
        "isUsed":              False,
        "recStartDate":        now.strftime("%Y-%m-%d"),
        "recEndDate":          None,
    }
    db.reference(f"{QR_REF}/{qr_id}").set(qr_record)

    return {
        "message":      "Meal request placed successfully",
        "dailyMealId":  daily_meal_id,
        "qrId":         qr_id,
        "expiresAt":    expires_at.isoformat() + "Z",
        "qrPayload":    qr_id,   # frontend encodes this into the actual QR image
    }

# ─── Scan QR (delivery boy) ────────────────────────────────────────────────────
@router.post("/scan/{qr_id}")
def scan_qr(
    qr_id: str,
    current_user: dict = Depends(require_role("delivery_boy"))
):
    """
    Delivery boy scans QR → marks meal as 'delivered'.
    Validates: QR exists, not expired, not already used.
    """
    qr = db.reference(f"{QR_REF}/{qr_id}").get()
    if not qr:
        return {"success": False, "message": "QR code not found"}

    if qr.get("isUsed"):
        return {"success": False, "message": "QR already scanned"}

    expires_at = datetime.fromisoformat(qr["expiresAt"].replace("Z", ""))
    if datetime.utcnow() > expires_at:
        return {"success": False, "message": "QR code has expired"}

    now = datetime.utcnow()

    # Mark QR as used
    db.reference(f"{QR_REF}/{qr_id}").update({
        "isUsed":    True,
        "scannedBy": current_user.get("sub"),
        "scannedAt": now.isoformat() + "Z",
        "recEndDate": now.strftime("%Y-%m-%d"),
    })

    # Update meal status to delivered
    db.reference(f"{DAILY_MEAL_REF}/{qr['dailyMealId']}").update({
        "status":     "delivered",
        "recEndDate": now.strftime("%Y-%m-%d"),
    })

    return {"success": True, "message": "Meal delivered successfully", "dailyMealId": qr["dailyMealId"]}

# ─── Admin: view all meal requests ────────────────────────────────────────────
@router.get("/all")
def get_all_meals(
    current_user: dict = Depends(require_role("superadmin", "admin"))
):
    """Admin/SuperAdmin can see all meal requests."""
    meals = db.reference(DAILY_MEAL_REF).get() or {}
    return list(meals.values())

# ─── User: view own meal history ──────────────────────────────────────────────
@router.get("/my")
def get_my_meals(
    current_user: dict = Depends(require_role("user"))
):
    """User sees only their own meal requests."""
    user_id = current_user.get("sub")
    meals   = db.reference(DAILY_MEAL_REF).get() or {}
    return [m for m in meals.values() if m.get("userId") == user_id]