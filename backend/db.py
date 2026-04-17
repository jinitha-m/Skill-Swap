from pymongo import MongoClient

try:
    client = MongoClient("mongodb://localhost:27017/")
    db = client["skillswap_db"]

    skills_collection = db["skills"]
    recommendations_collection = db["recommendations"]
    users_collection = db["users"]  # keep for AI if needed

    print("✅ Connected to MongoDB successfully!")
except Exception as e:
    print("❌ MongoDB connection error:", e)
