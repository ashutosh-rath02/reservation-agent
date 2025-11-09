"""Database seeding utility."""
import csv
import random
import os
from app.models.database import SessionLocal
from app.models import init_db, Restaurant

def generate_restaurants():
    """Generate sample restaurant data."""
    cities = ["New York", "San Francisco", "Los Angeles", "Chicago", "Boston", "Seattle", "Miami", "Austin"]
    cuisines = ["Italian", "French", "Japanese", "Mexican", "American", "Thai", "Indian", "Mediterranean", "Chinese", "Korean"]
    tags_list = ["romantic", "family-friendly", "outdoor-seating", "vegetarian", "vegan", "gluten-free", "bar", "brunch", "late-night", "fine-dining", "casual"]
    
    restaurants = []
    for i in range(1, 101):
        city = random.choice(cities)
        cuisine = random.choice(cuisines)
        num_tags = random.randint(2, 5)
        selected_tags = random.sample(tags_list, num_tags)
        
        restaurant = {
            "id": i,
            "name": f"{cuisine} Restaurant {i}",
            "address": f"{random.randint(100, 9999)} {random.choice(['Main', 'Park', 'Broadway', 'Market', 'Oak'])} St",
            "city": city,
            "latitude": round(random.uniform(40.5, 41.0) if city == "New York" else random.uniform(37.5, 38.0), 6),
            "longitude": round(random.uniform(-74.0, -73.5) if city == "New York" else random.uniform(-122.5, -122.0), 6),
            "cuisine": cuisine,
            "capacity": random.randint(20, 150),
            "avg_spend": round(random.uniform(25, 150), 2),
            "rating": round(random.uniform(3.5, 5.0), 1),
            "tags": ",".join(selected_tags)
        }
        restaurants.append(restaurant)
    
    return restaurants

def seed_database():
    """Seed the database with restaurant data."""
    init_db()
    db = SessionLocal()
    
    try:
        # Clear existing restaurants
        try:
            db.query(Restaurant).delete()
            db.commit()
        except Exception as e:
            db.rollback()
            from sqlalchemy import text
            db.execute(text("TRUNCATE TABLE restaurants RESTART IDENTITY CASCADE"))
            db.commit()
        
        restaurants = generate_restaurants()
        
        for r_data in restaurants:
            restaurant = Restaurant(**r_data)
            db.add(restaurant)
        
        db.commit()
        print(f"Seeded {len(restaurants)} restaurants successfully!")
        
        # Also save to CSV
        csv_path = "data/restaurants_seed.csv"
        os.makedirs("data", exist_ok=True)
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            if restaurants:
                writer = csv.DictWriter(f, fieldnames=restaurants[0].keys())
                writer.writeheader()
                writer.writerows(restaurants)
        print(f"Saved restaurant data to {csv_path}")
        
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()

