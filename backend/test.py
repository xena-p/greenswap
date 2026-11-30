"""Quick connectivity check: python test.py (uses the same .env settings as the app)."""
from db import cluster

try:
    cluster.admin.command("ping")
    print("✅ Connected to MongoDB!")
except Exception as e:
    print("❌ Connection failed:", e)
