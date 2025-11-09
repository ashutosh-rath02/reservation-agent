"""Notify tool implementation (mock SMS/email)."""
from typing import Dict, Optional

def notify(
    reservation_id: int,
    method: str = "sms",  # sms or email
    message: Optional[str] = None
) -> Dict:
    """Mock notification service."""
    # In production, this would integrate with Twilio, SendGrid, etc.
    # For prototype, just log the notification
    
    default_message = f"Your reservation #{reservation_id} has been confirmed!"
    if message:
        default_message = message
    
    return {
        "ok": True,
        "method": method,
        "reservation_id": reservation_id,
        "message": default_message,
        "status": "sent",
        "note": "Mock notification - not actually sent in prototype"
    }

