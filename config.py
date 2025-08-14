# config.py
import os
from pymongo import MongoClient
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

MONGODB_URI = os.getenv("MONGO_URI")  # Make sure this matches your .env key
DB_NAME = os.getenv("DB_NAME", "ocr_db")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")

# Create upload directory if it doesn't exist
os.makedirs(UPLOAD_DIR, exist_ok=True)

client = MongoClient(MONGODB_URI)
db = client[DB_NAME]
