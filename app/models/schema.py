"""SQLAlchemy database models."""
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

Base = declarative_base()

class Restaurant(Base):
    __tablename__ = "restaurants"
    
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    address = Column(String)
    city = Column(String)
    latitude = Column(Float)
    longitude = Column(Float)
    cuisine = Column(String)
    capacity = Column(Integer)
    avg_spend = Column(Float)
    rating = Column(Float)
    tags = Column(String)  # comma-separated tags
    
    reservations = relationship("Reservation", back_populates="restaurant")
    holds = relationship("Hold", back_populates="restaurant")

class Reservation(Base):
    __tablename__ = "reservations"
    
    id = Column(Integer, primary_key=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id"))
    customer_id = Column(Integer, ForeignKey("customers.id"))
    datetime_start = Column(DateTime, nullable=False)
    datetime_end = Column(DateTime)
    party_size = Column(Integer, nullable=False)
    status = Column(String, default="CONFIRMED")  # CONFIRMED, HOLD, CANCELLED
    hold_token = Column(String)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    channel = Column(String, default="chat")
    notes = Column(Text)
    idempotency_key = Column(String, unique=True)
    
    restaurant = relationship("Restaurant", back_populates="reservations")
    customer = relationship("Customer", back_populates="reservations")

class Hold(Base):
    __tablename__ = "holds"
    
    hold_token = Column(String, primary_key=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id"))
    datetime = Column(DateTime, nullable=False)
    party_size = Column(Integer, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    restaurant = relationship("Restaurant", back_populates="holds")

class Customer(Base):
    __tablename__ = "customers"
    
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    phone = Column(String)
    email = Column(String)
    preferences_json = Column(JSON)
    
    reservations = relationship("Reservation", back_populates="customer")

class LLMLog(Base):
    __tablename__ = "llm_logs"
    
    id = Column(Integer, primary_key=True)
    session_id = Column(String)
    user_msg = Column(Text)
    system_prompt = Column(Text)
    llm_response = Column(Text)
    tool_call = Column(JSON)
    tool_result = Column(JSON)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))

