"""CheckAvailability tool implementation."""
from typing import Dict
from sqlalchemy.orm import Session
from app.models import Restaurant, Reservation, Hold
from datetime import datetime, timedelta, timezone
import secrets
import string

HOLD_DURATION_SECONDS = 120  # 2 minutes

def generate_hold_token():
    """Generate a unique hold token."""
    return "hold_" + ''.join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(16))

def check_availability(
    db: Session,
    restaurant_id: int,
    datetime_str: str,
    party_size: int
) -> Dict:
    """Check availability and optionally create a hold."""
    try:
        # Parse datetime
        try:
            target_datetime = datetime.fromisoformat(datetime_str.replace("Z", "+00:00"))
        except:
            return {
                "ok": False,
                "code": "INVALID_DATETIME",
                "message": "Invalid datetime format. Use ISO format: YYYY-MM-DDTHH:MM:SS"
            }
        
        # Get restaurant
        restaurant = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
        if not restaurant:
            return {
                "ok": False,
                "code": "RESTAURANT_NOT_FOUND",
                "message": f"Restaurant {restaurant_id} not found"
            }
        
        # Check existing reservations and holds
        window_start = target_datetime - timedelta(hours=2)
        window_end = target_datetime + timedelta(hours=2)
        
        existing_reservations = db.query(Reservation).filter(
            Reservation.restaurant_id == restaurant_id,
            Reservation.status.in_(["CONFIRMED", "HOLD"]),
            Reservation.datetime_start >= window_start,
            Reservation.datetime_start <= window_end
        ).all()
        
        existing_holds = db.query(Hold).filter(
            Hold.restaurant_id == restaurant_id,
            Hold.datetime >= window_start,
            Hold.datetime <= window_end,
            Hold.expires_at > datetime.now(timezone.utc)
        ).all()
        
        # Calculate reserved seats
        reserved_seats = sum(r.party_size for r in existing_reservations)
        held_seats = sum(h.party_size for h in existing_holds)
        total_reserved = reserved_seats + held_seats
        
        available_seats = restaurant.capacity - total_reserved
        is_available = available_seats >= party_size
        
        # Create hold token if available
        hold_token = None
        expires_in_seconds = None
        
        if is_available:
            hold_token = generate_hold_token()
            expires_at = datetime.now(timezone.utc) + timedelta(seconds=HOLD_DURATION_SECONDS)
            
            # Create hold record
            hold = Hold(
                hold_token=hold_token,
                restaurant_id=restaurant_id,
                datetime=target_datetime,
                party_size=party_size,
                expires_at=expires_at
            )
            db.add(hold)
            db.commit()
            
            expires_in_seconds = HOLD_DURATION_SECONDS
        
        return {
            "ok": True,
            "restaurant_id": restaurant_id,
            "datetime": datetime_str,
            "available": is_available,
            "available_seats": available_seats,
            "party_size": party_size,
            "hold_token": hold_token,
            "expires_in_seconds": expires_in_seconds
        }
        
    except Exception as e:
        db.rollback()
        return {
            "ok": False,
            "code": "AVAILABILITY_ERROR",
            "message": str(e)
        }

