import os

import pymongo
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.environ.get("MONGO_URI")
if not MONGO_URI:
    MONGO_PASS = os.environ.get("MONGO_PASS")
    if not MONGO_PASS:
        raise ValueError("Set MONGO_URI or MONGO_PASS in backend/.env (see .env.example).")
    MONGO_URI = (
        f"mongodb+srv://xenap26_db_user:{MONGO_PASS}@cluster0.htg8qve.mongodb.net/"
        "?retryWrites=true&w=majority&appName=Cluster0"
    )

cluster = pymongo.MongoClient(MONGO_URI)
db = cluster["UserData"]

users_col = db["flask_mongo"]
items_col = db["items"]
exchanges_col = db["exchanges"]
