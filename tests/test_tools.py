"""Unit tests for tool endpoints."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, Restaurant, Customer
from tools.recommend import recommend_venues
from tools.availability import check_availability
from tools.reservation import create_reservation
from datetime import datetime, timedelta

# Test database
TEST_DB_URL = "sqlite:///./test_reservations.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture
def db():
    """Create test database."""
    Base.metadata.create_all(bind=engine)
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture
def sample_restaurant(db):
    """Create a sample restaurant."""
    restaurant = Restaurant(
        name="Test Restaurant",
        address="123 Test St",
        city="New York",
        latitude=40.7128,
        longitude=-74.0060,
        cuisine="Italian",
        capacity=50,
        avg_spend=50.0,
        rating=4.5,
        tags="romantic,family-friendly"
    )
    db.add(restaurant)
    db.commit()
    return restaurant

def test_recommend_venues(db, sample_restaurant):
    """Test venue recommendation."""
    result = recommend_venues(
        db,
        city="New York",
        party_size=2,
        limit=5
    )
    assert result["ok"] is True
    assert len(result["venues"]) > 0

def test_check_availability(db, sample_restaurant):
    """Test availability checking."""
    future_dt = (datetime.now() + timedelta(days=1)).isoformat()
    result = check_availability(
        db,
        restaurant_id=sample_restaurant.id,
        datetime_str=future_dt,
        party_size=2
    )
    assert result["ok"] is True
    assert result["available"] is True
    assert "hold_token" in result

def test_create_reservation(db, sample_restaurant):
    """Test reservation creation."""
    future_dt = (datetime.now() + timedelta(days=1)).isoformat()
    
    # First check availability to get hold token
    avail_result = check_availability(
        db,
        restaurant_id=sample_restaurant.id,
        datetime_str=future_dt,
        party_size=2
    )
    
    result = create_reservation(
        db,
        restaurant_id=sample_restaurant.id,
        datetime_str=future_dt,
        party_size=2,
        customer={
            "name": "Test User",
            "phone": "555-1234",
            "email": "test@example.com"
        },
        hold_token=avail_result.get("hold_token")
    )
    
    assert result["ok"] is True
    assert "reservation_id" in result

if __name__ == "__main__":
    pytest.main([__file__, "-v"])

