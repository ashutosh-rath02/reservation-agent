"""CreateReservation, ModifyReservation, CancelReservation tool implementations."""
from typing import Dict, Optional
from sqlalchemy.orm import Session
from app.models import Restaurant, Reservation, Customer, Hold
from datetime import datetime, timedelta, timezone
import secrets
import string

def generate_idempotency_key():
    """Generate an idempotency key."""
    return "idemp_" + ''.join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(16))

def create_reservation(
    db: Session,
    restaurant_id: int,
    datetime_str: str,
    party_size: int,
    customer: Dict,
    hold_token: Optional[str] = None,
    notes: Optional[str] = None,
    idempotency_key: Optional[str] = None
) -> Dict:
    """Create a reservation."""
    try:
        # Check idempotency
        if idempotency_key:
            existing = db.query(Reservation).filter(
                Reservation.idempotency_key == idempotency_key
            ).first()
            if existing:
                return {
                    "ok": True,
                    "reservation_id": existing.id,
                    "message": "Reservation already exists (idempotent)",
                    "reservation": {
                        "id": existing.id,
                        "restaurant_id": existing.restaurant_id,
                        "datetime": existing.datetime_start.isoformat(),
                        "party_size": existing.party_size,
                        "status": existing.status
                    }
                }
        
        # Parse datetime
        try:
            target_datetime = datetime.fromisoformat(datetime_str.replace("Z", "+00:00"))
        except:
            return {
                "ok": False,
                "code": "INVALID_DATETIME",
                "message": "Invalid datetime format"
            }
        
        # Validate customer info
        if not customer.get("name") or not customer.get("phone"):
            return {
                "ok": False,
                "code": "MISSING_CUSTOMER_INFO",
                "message": "Customer name and phone are required"
            }
        
        # Get or create customer
        customer_obj = db.query(Customer).filter(
            Customer.phone == customer["phone"]
        ).first()
        
        if not customer_obj:
            customer_obj = Customer(
                name=customer["name"],
                phone=customer["phone"],
                email=customer.get("email")
            )
            db.add(customer_obj)
            db.flush()
        
        # Validate hold token if provided
        if hold_token:
            hold = db.query(Hold).filter(
                Hold.hold_token == hold_token,
                Hold.expires_at > datetime.now(timezone.utc)
            ).first()
            
            if not hold:
                return {
                    "ok": False,
                    "code": "INVALID_HOLD_TOKEN",
                    "message": "Hold token is invalid or expired"
                }
            
            if hold.restaurant_id != restaurant_id or hold.party_size != party_size:
                return {
                    "ok": False,
                    "code": "HOLD_MISMATCH",
                    "message": "Hold token does not match reservation parameters"
                }
        
        # Double-check availability in transaction
        restaurant = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
        if not restaurant:
            return {
                "ok": False,
                "code": "RESTAURANT_NOT_FOUND",
                "message": "Restaurant not found"
            }
        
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
        
        # Don't count the hold we're about to consume
        if hold_token:
            existing_holds = [h for h in existing_holds if h.hold_token != hold_token]
        
        reserved_seats = sum(r.party_size for r in existing_reservations)
        held_seats = sum(h.party_size for h in existing_holds)
        available_seats = restaurant.capacity - reserved_seats - held_seats
        
        if available_seats < party_size:
            return {
                "ok": False,
                "code": "SLOTS_UNAVAILABLE",
                "message": f"Not enough seats available. Only {available_seats} seats available for party of {party_size}"
            }
        
        # Create reservation
        reservation = Reservation(
            restaurant_id=restaurant_id,
            customer_id=customer_obj.id,
            datetime_start=target_datetime,
            datetime_end=target_datetime + timedelta(hours=2),
            party_size=party_size,
            status="CONFIRMED",
            hold_token=hold_token,
            notes=notes,
            idempotency_key=idempotency_key or generate_idempotency_key(),
            channel="chat"
        )
        
        db.add(reservation)
        
        # Delete hold token if used
        if hold_token:
            db.query(Hold).filter(Hold.hold_token == hold_token).delete()
        
        db.commit()
        
        return {
            "ok": True,
            "reservation_id": reservation.id,
            "message": "Reservation created successfully",
            "reservation": {
                "id": reservation.id,
                "restaurant_id": reservation.restaurant_id,
                "restaurant_name": restaurant.name,
                "datetime": reservation.datetime_start.isoformat(),
                "party_size": reservation.party_size,
                "status": reservation.status,
                "customer_name": customer_obj.name,
                "customer_phone": customer_obj.phone
            }
        }
        
    except Exception as e:
        db.rollback()
        return {
            "ok": False,
            "code": "RESERVATION_ERROR",
            "message": str(e)
        }

def modify_reservation(
    db: Session,
    reservation_id: int,
    datetime_str: Optional[str] = None,
    party_size: Optional[int] = None,
    notes: Optional[str] = None
) -> Dict:
    """Modify an existing reservation."""
    try:
        reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
        if not reservation:
            return {
                "ok": False,
                "code": "RESERVATION_NOT_FOUND",
                "message": "Reservation not found"
            }
        
        if reservation.status == "CANCELLED":
            return {
                "ok": False,
                "code": "RESERVATION_CANCELLED",
                "message": "Cannot modify a cancelled reservation"
            }
        
        # Update fields
        if datetime_str:
            try:
                new_datetime = datetime.fromisoformat(datetime_str.replace("Z", "+00:00"))
                reservation.datetime_start = new_datetime
                reservation.datetime_end = new_datetime + timedelta(hours=2)
            except:
                return {
                    "ok": False,
                    "code": "INVALID_DATETIME",
                    "message": "Invalid datetime format"
                }
        
        if party_size:
            reservation.party_size = party_size
        
        if notes:
            reservation.notes = notes
        
        reservation.updated_at = datetime.now(timezone.utc)
        db.commit()
        
        restaurant = db.query(Restaurant).filter(Restaurant.id == reservation.restaurant_id).first()
        
        return {
            "ok": True,
            "reservation_id": reservation.id,
            "message": "Reservation modified successfully",
            "reservation": {
                "id": reservation.id,
                "restaurant_id": reservation.restaurant_id,
                "restaurant_name": restaurant.name if restaurant else None,
                "datetime": reservation.datetime_start.isoformat(),
                "party_size": reservation.party_size,
                "status": reservation.status
            }
        }
        
    except Exception as e:
        db.rollback()
        return {
            "ok": False,
            "code": "MODIFY_ERROR",
            "message": str(e)
        }

def cancel_reservation(
    db: Session,
    reservation_id: int
) -> Dict:
    """Cancel a reservation."""
    try:
        reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
        if not reservation:
            return {
                "ok": False,
                "code": "RESERVATION_NOT_FOUND",
                "message": "Reservation not found"
            }
        
        if reservation.status == "CANCELLED":
            return {
                "ok": True,
                "reservation_id": reservation.id,
                "message": "Reservation already cancelled"
            }
        
        reservation.status = "CANCELLED"
        reservation.updated_at = datetime.now(timezone.utc)
        db.commit()
        
        return {
            "ok": True,
            "reservation_id": reservation.id,
            "message": "Reservation cancelled successfully"
        }
        
    except Exception as e:
        db.rollback()
        return {
            "ok": False,
            "code": "CANCEL_ERROR",
            "message": str(e)
        }

