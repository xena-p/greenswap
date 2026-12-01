import os
from urllib.parse import quote_plus

import gridfs
import pymongo
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = (os.environ.get("MONGO_URI") or "").strip()
if not MONGO_URI:
    MONGO_PASS = (os.environ.get("MONGO_PASS") or "").strip()
    if not MONGO_PASS:
        raise ValueError("Set MONGO_URI or MONGO_PASS in backend/.env (see .env.example).")
    MONGO_URI = (
        f"mongodb+srv://xenap26_db_user:{quote_plus(MONGO_PASS)}@cluster0.htg8qve.mongodb.net/"
        "?retryWrites=true&w=majority&appName=Cluster0"
    )

# Atlas's sample string is "...:<db_password>@..."; the angle brackets must go too,
# otherwise every query fails with "bad auth" (code 8000).
if "<" in MONGO_URI or ">" in MONGO_URI:
    raise ValueError(
        "MONGO_URI still contains < or >. Replace the whole <db_password> placeholder, "
        "brackets included, with the database user's password."
    )

cluster = pymongo.MongoClient(MONGO_URI)
db = cluster["UserData"]

users_col = db["flask_mongo"]
items_col = db["items"]
exchanges_col = db["exchanges"]

# Uploaded images live in MongoDB (GridFS) rather than on the server's disk,
# because hosts like Render wipe the disk on every deploy/restart.
images_fs = gridfs.GridFS(db, collection="images")
