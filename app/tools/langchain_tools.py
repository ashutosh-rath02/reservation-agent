"""LangChain tool definitions for the reservation system."""
from typing import Optional, Dict
from sqlalchemy.orm import Session
from app.tools.recommend import recommend_venues
from app.tools.availability import check_availability
from app.tools.reservation import create_reservation, modify_reservation, cancel_reservation
from app.tools.notify import notify
from pydantic import BaseModel, Field

from langchain_core.tools import StructuredTool


class RecommendVenuesInput(BaseModel):
    """Input schema for RecommendVenues tool."""
    city: Optional[str] = Field(default=None, description="City name (e.g., 'New York')")
    location_text: Optional[str] = Field(default=None, description="Location description (e.g., 'Central Park, NY')")
    party_size: int = Field(default=2, description="Number of people in the party")
    datetime: Optional[str] = Field(default=None, description="ISO datetime format YYYY-MM-DDTHH:MM:SS")
    filters: Optional[Dict] = Field(default=None, description="Filters like cuisine, tags")
    limit: int = Field(default=3, description="Number of results to return")


class CheckAvailabilityInput(BaseModel):
    """Input schema for CheckAvailability tool."""
    restaurant_id: int = Field(..., description="Restaurant ID")
    datetime: str = Field(..., description="ISO datetime format YYYY-MM-DDTHH:MM:SS")
    party_size: int = Field(..., description="Number of people")


class CreateReservationInput(BaseModel):
    """Input schema for CreateReservation tool."""
    restaurant_id: int = Field(..., description="Restaurant ID")
    datetime: str = Field(..., description="ISO datetime format YYYY-MM-DDTHH:MM:SS")
    party_size: int = Field(..., description="Number of people")
    customer: Dict = Field(..., description="Customer info: {name: str, phone: str, email: str|null}")
    hold_token: Optional[str] = Field(None, description="Hold token from CheckAvailability")
    notes: Optional[str] = Field(None, description="Special requests or notes")


class ModifyReservationInput(BaseModel):
    """Input schema for ModifyReservation tool."""
    reservation_id: int = Field(..., description="Reservation ID")
    datetime: Optional[str] = Field(None, description="New ISO datetime")
    party_size: Optional[int] = Field(None, description="New party size")
    notes: Optional[str] = Field(None, description="Updated notes")


class CancelReservationInput(BaseModel):
    """Input schema for CancelReservation tool."""
    reservation_id: int = Field(..., description="Reservation ID to cancel")


class NotifyInput(BaseModel):
    """Input schema for Notify tool."""
    reservation_id: int = Field(..., description="Reservation ID")
    method: str = Field("sms", description="Notification method: 'sms' or 'email'")
    message: Optional[str] = Field(None, description="Custom message")


def create_tools(db: Session) -> list:
    """Create LangChain tools for the reservation system."""
    
    def recommend_venues_tool(**kwargs) -> str:
        """Find and recommend restaurants based on criteria."""
        # Extract parameters with defaults
        city = kwargs.get('city')
        location_text = kwargs.get('location_text')
        party_size = kwargs.get('party_size', 2)
        datetime = kwargs.get('datetime')
        filters = kwargs.get('filters')
        limit = kwargs.get('limit', 3)
        
        result = recommend_venues(
            db,
            city=city,
            location_text=location_text,
            party_size=party_size,
            datetime_str=datetime,
            filters=filters,
            limit=limit
        )
        return str(result)
    
    def check_availability_tool(
        restaurant_id: int,
        datetime: str,
        party_size: int
    ) -> str:
        """Check if a restaurant has availability and create a hold."""
        result = check_availability(
            db,
            restaurant_id=restaurant_id,
            datetime_str=datetime,
            party_size=party_size
        )
        return str(result)
    
    def create_reservation_tool(
        restaurant_id: int,
        datetime: str,
        party_size: int,
        customer: Dict,
        hold_token: Optional[str],
        notes: Optional[str]
    ) -> str:
        """Create a confirmed reservation."""
        result = create_reservation(
            db,
            restaurant_id=restaurant_id,
            datetime_str=datetime,
            party_size=party_size,
            customer=customer,
            hold_token=hold_token,
            notes=notes
        )
        return str(result)
    
    def modify_reservation_tool(
        reservation_id: int,
        datetime: Optional[str],
        party_size: Optional[int],
        notes: Optional[str]
    ) -> str:
        """Modify an existing reservation."""
        result = modify_reservation(
            db,
            reservation_id=reservation_id,
            datetime_str=datetime,
            party_size=party_size,
            notes=notes
        )
        return str(result)
    
    def cancel_reservation_tool(reservation_id: int) -> str:
        """Cancel a reservation."""
        result = cancel_reservation(db, reservation_id=reservation_id)
        return str(result)
    
    def notify_tool(
        reservation_id: int,
        method: str,
        message: Optional[str]
    ) -> str:
        """Send notification (mock for prototype)."""
        result = notify(
            reservation_id=reservation_id,
            method=method,
            message=message
        )
        return str(result)
    
    tools = [
        StructuredTool.from_function(
            func=recommend_venues_tool,
            name="RecommendVenues",
            description="Find and recommend restaurants based on location, cuisine, party size, and availability",
            args_schema=RecommendVenuesInput,
        ),
        StructuredTool.from_function(
            func=check_availability_tool,
            name="CheckAvailability",
            description="Check if a restaurant has availability for a specific datetime and party size. Returns a hold_token if available.",
            args_schema=CheckAvailabilityInput,
        ),
        StructuredTool.from_function(
            func=create_reservation_tool,
            name="CreateReservation",
            description="Create a confirmed reservation. Use CheckAvailability first to get a hold_token.",
            args_schema=CreateReservationInput,
        ),
        StructuredTool.from_function(
            func=modify_reservation_tool,
            name="ModifyReservation",
            description="Modify an existing reservation (change time, party size, or notes)",
            args_schema=ModifyReservationInput,
        ),
        StructuredTool.from_function(
            func=cancel_reservation_tool,
            name="CancelReservation",
            description="Cancel a reservation by reservation ID",
            args_schema=CancelReservationInput,
        ),
        StructuredTool.from_function(
            func=notify_tool,
            name="Notify",
            description="Send SMS or email notification about a reservation (mock for prototype)",
            args_schema=NotifyInput,
        ),
    ]
    
    return tools

