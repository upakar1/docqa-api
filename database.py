import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()  # Load .env variables

MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    raise Exception("MONGO_URI environment variable not set")

client = AsyncIOMotorClient(MONGO_URI)
db = client["fastapi_ocr"]  # database name

def get_database():
    return db
