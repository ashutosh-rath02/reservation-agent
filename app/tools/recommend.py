"""RecommendVenues tool implementation."""
from typing import Optional, Dict, List
from sqlalchemy.orm import Session
from app.models import Restaurant, Reservation, Hold
from datetime import datetime, timedelta
import math

def calculate_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two coordinates in miles (Haversine formula)."""
    if not all([lat1, lon1, lat2, lon2]):
        return float('inf')
    
    R = 3959  # Earth radius in miles
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat/2)**2 + 
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * 
         math.sin(dlon/2)**2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

def recommend_venues(
    db: Session,
    city: Optional[str] = None,
    location_text: Optional[str] = None,
    party_size: int = 2,
    datetime_str: Optional[str] = None,
    filters: Optional[Dict] = None,
    limit: int = 3
) -> Dict:
    """Recommend venues based on criteria."""
    try:
        filters = filters or {}
        query = db.query(Restaurant)
        
        # Filter by city
        if city:
            query = query.filter(Restaurant.city.ilike(f"%{city}%"))
        
        # Get all restaurants
        restaurants = query.all()
        
        # Score each restaurant
        scored_restaurants = []
        target_datetime = None
        if datetime_str:
            try:
                target_datetime = datetime.fromisoformat(datetime_str.replace("Z", "+00:00"))
            except:
                pass
        
        # Get location coordinates if provided
        target_lat = None
        target_lon = None
        if location_text:
            # Simple heuristic: if location_text contains coordinates or known locations
            # For prototype, we'll use city center coordinates
            if "Central Park" in location_text or "NY" in location_text or "New York" in location_text:
                target_lat, target_lon = 40.7829, -73.9654
            elif "SF" in location_text or "San Francisco" in location_text:
                target_lat, target_lon = 37.7749, -122.4194
            # Add more location mappings as needed
        
        for restaurant in restaurants:
            score = 0.0
            
            # Availability score (0-1)
            availability_score = 1.0
            if target_datetime:
                # Check if restaurant has capacity
                existing_reservations = db.query(Reservation).filter(
                    Reservation.restaurant_id == restaurant.id,
                    Reservation.status.in_(["CONFIRMED", "HOLD"]),
                    Reservation.datetime_start <= target_datetime + timedelta(hours=2),
                    Reservation.datetime_start >= target_datetime - timedelta(hours=2)
                ).all()
                
                total_reserved = sum(r.party_size for r in existing_reservations)
                available_seats = restaurant.capacity - total_reserved
                
                if available_seats < party_size:
                    availability_score = 0.0
                else:
                    availability_score = min(1.0, available_seats / restaurant.capacity)
            
            # Distance score (0-1, closer is better)
            distance_score = 1.0
            if target_lat and target_lon and restaurant.latitude and restaurant.longitude:
                distance = calculate_distance(target_lat, target_lon, restaurant.latitude, restaurant.longitude)
                # Normalize: 0-10 miles = 1.0, 10-20 = 0.8, 20-30 = 0.6, etc.
                distance_score = max(0.0, 1.0 - (distance / 50.0))
            
            # Cuisine match (if filter specified)
            cuisine_score = 1.0
            if filters.get("cuisine"):
                if filters["cuisine"].lower() in restaurant.cuisine.lower():
                    cuisine_score = 1.0
                else:
                    cuisine_score = 0.3
            
            # Rating score (normalized 0-1)
            rating_score = restaurant.rating / 5.0 if restaurant.rating else 0.5
            
            # Party size fit
            party_size_score = 1.0
            if restaurant.capacity and party_size > restaurant.capacity:
                party_size_score = 0.0
            elif restaurant.capacity:
                party_size_score = min(1.0, restaurant.capacity / (party_size * 2))
            
            # Weighted sum
            score = (
                0.3 * availability_score +
                0.2 * distance_score +
                0.15 * cuisine_score +
                0.2 * rating_score +
                0.15 * party_size_score
            )
            
            # Apply tag filters
            if filters.get("tags"):
                restaurant_tags = [t.strip().lower() for t in restaurant.tags.split(",")] if restaurant.tags else []
                filter_tags = [t.strip().lower() for t in filters["tags"]]
                if not any(tag in restaurant_tags for tag in filter_tags):
                    score *= 0.5  # Penalize but don't exclude
            
            scored_restaurants.append({
                "restaurant": restaurant,
                "score": score,
                "availability_score": availability_score,
                "distance_score": distance_score
            })
        
        # Sort by score and return top N
        scored_restaurants.sort(key=lambda x: x["score"], reverse=True)
        top_restaurants = scored_restaurants[:limit]
        
        results = []
        for item in top_restaurants:
            r = item["restaurant"]
            results.append({
                "restaurant_id": r.id,
                "name": r.name,
                "address": r.address,
                "city": r.city,
                "cuisine": r.cuisine,
                "rating": r.rating,
                "avg_spend": r.avg_spend,
                "capacity": r.capacity,
                "tags": r.tags.split(",") if r.tags else [],
                "score": round(item["score"], 3),
                "latitude": r.latitude,
                "longitude": r.longitude
            })
        
        return {
            "ok": True,
            "venues": results,
            "count": len(results)
        }
        
    except Exception as e:
        return {
            "ok": False,
            "code": "RECOMMENDATION_ERROR",
            "message": str(e),
            "venues": []
        }

