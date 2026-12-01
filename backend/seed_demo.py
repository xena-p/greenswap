"""Create (or reset) the public demo account and the sample data around it.

    python seed_demo.py

Wipes everything the demo setup owns (the demo user, the sample "neighbour" users,
their items, exchanges and uploaded images, and any likes they left on real users'
items), then builds it all again fresh. Real users' accounts and items are untouched,
so it's safe to run against the production database, and it's what the nightly GitHub
Action runs so visitors always find the demo in a clean state.

Credentials default to DEMO_EMAIL / DEMO_PASSWORD below and can be overridden with
environment variables of the same name (keep the frontend's NEXT_PUBLIC_DEMO_* in sync).
"""
import os
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from werkzeug.security import generate_password_hash

from db import exchanges_col, images_fs, items_col, users_col

DEMO_EMAIL = os.environ.get("DEMO_EMAIL", "demo@greenswap.example")
DEMO_PASSWORD = os.environ.get("DEMO_PASSWORD", "trygreenswap")

NOW = datetime.now(timezone.utc)


# ---- Placeholder artwork (inline SVG, so the demo needs no image hosting) ----

def _svg_data_uri(svg):
    return "data:image/svg+xml;utf8," + quote(svg)


def item_image(emoji, bg):
    return _svg_data_uri(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="600">'
        f'<rect width="100%" height="100%" fill="{bg}"/>'
        f'<text x="50%" y="52%" font-size="260" text-anchor="middle" dominant-baseline="middle">{emoji}</text>'
        f"</svg>"
    )


def avatar_image(initial, bg):
    return _svg_data_uri(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200">'
        f'<rect width="100%" height="100%" fill="{bg}"/>'
        f'<text x="50%" y="54%" font-size="96" font-family="sans-serif" font-weight="700" fill="#ffffff" '
        f'text-anchor="middle" dominant-baseline="middle">{initial}</text>'
        f"</svg>"
    )


# ---- Sample data ----
# `key`s are only used inside this script to wire up likes and exchanges.

USERS = [
    {
        "key": "demo",
        "username": "Demo User",
        "email": DEMO_EMAIL,
        "password": DEMO_PASSWORD,
        "bio": "Hi! I'm the demo account. Swipe around, like things, and check out my matches.",
        "location": "Toronto, ON",
        "color": "#059669",
        "rating": 4.8,
    },
    {"key": "maya", "username": "Maya Chen", "bio": "Plant mom, thrift lover, always decluttering.",
     "location": "Toronto, ON", "color": "#db2777", "rating": 4.9},
    {"key": "jordan", "username": "Jordan Patel", "bio": "Student trading textbooks and gear I've outgrown.",
     "location": "Mississauga, ON", "color": "#2563eb", "rating": 4.7},
    {"key": "sam", "username": "Sam Rivera", "bio": "Cyclist and weekend hiker. Happy to swap outdoor stuff.",
     "location": "Toronto, ON", "color": "#ea580c", "rating": 5.0},
    {"key": "priya", "username": "Priya Singh", "bio": "Bookworm. Will trade novels for kitchen things.",
     "location": "Markham, ON", "color": "#7c3aed", "rating": 4.6},
]

ITEMS = [
    # Demo user's own items
    {"key": "d_lamp", "owner": "demo", "title": "Brass desk lamp", "emoji": "💡", "bg": "#fef3c7",
     "description": "Warm-light desk lamp, works perfectly. Moving and can't take it.",
     "category": "Home", "condition": "Good"},
    {"key": "d_jacket", "owner": "demo", "title": "Denim jacket (M)", "emoji": "🧥", "bg": "#dbeafe",
     "description": "Classic denim jacket, size M, barely worn.", "category": "Clothing", "condition": "Like new"},
    {"key": "d_plant", "owner": "demo", "title": "Pothos cutting in pot", "emoji": "🪴", "bg": "#dcfce7",
     "description": "Healthy pothos with a ceramic pot. Very easy to care for.", "category": "Plants",
     "condition": "New"},
    {"key": "d_headphones", "owner": "demo", "title": "Wired headphones", "emoji": "🎧", "bg": "#e0e7ff",
     "description": "Over-ear wired headphones, great sound, slight wear on the band.",
     "category": "Electronics", "condition": "Fair"},
    {"key": "d_mug", "owner": "demo", "title": "Handmade mug", "emoji": "☕", "bg": "#fee2e2",
     "description": "Pottery class mug. Swapped it already!", "category": "Home", "condition": "Good"},
    # Maya
    {"key": "m_monstera", "owner": "maya", "title": "Monstera plant", "emoji": "🌿", "bg": "#d1fae5",
     "description": "Big, happy monstera. Needs more space than my apartment has.", "category": "Plants",
     "condition": "Good"},
    {"key": "m_dress", "owner": "maya", "title": "Floral summer dress", "emoji": "👗", "bg": "#fce7f3",
     "description": "Size S, worn twice.", "category": "Clothing", "condition": "Like new"},
    {"key": "m_frame", "owner": "maya", "title": "Set of picture frames", "emoji": "🖼️", "bg": "#f5f5f4",
     "description": "Three wooden frames in different sizes.", "category": "Home", "condition": "Good"},
    # Jordan
    {"key": "j_calc", "owner": "jordan", "title": "Graphing calculator", "emoji": "🧮", "bg": "#e0f2fe",
     "description": "TI-84 style graphing calculator, batteries included.", "category": "Electronics",
     "condition": "Good"},
    {"key": "j_backpack", "owner": "jordan", "title": "Laptop backpack", "emoji": "🎒", "bg": "#ede9fe",
     "description": "Fits a 15\" laptop, lots of pockets.", "category": "Accessories", "condition": "Good"},
    {"key": "j_textbook", "owner": "jordan", "title": "Intro to Psychology textbook", "emoji": "📘",
     "bg": "#dbeafe", "description": "Some highlighting, otherwise clean.", "category": "Books",
     "condition": "Fair"},
    # Sam
    {"key": "s_helmet", "owner": "sam", "title": "Bike helmet", "emoji": "🚴", "bg": "#ffedd5",
     "description": "Adult size, never crashed in it.", "category": "Sports", "condition": "Like new"},
    {"key": "s_bottle", "owner": "sam", "title": "Insulated water bottle", "emoji": "🥤", "bg": "#cffafe",
     "description": "Keeps things cold all day.", "category": "Sports", "condition": "Good"},
    {"key": "s_tent", "owner": "sam", "title": "2-person tent", "emoji": "⛺", "bg": "#ecfccb",
     "description": "Lightweight tent, all poles and pegs included.", "category": "Outdoors",
     "condition": "Good"},
    # Priya
    {"key": "p_books", "owner": "priya", "title": "Stack of novels", "emoji": "📚", "bg": "#fef9c3",
     "description": "Five paperbacks: mystery and sci-fi.", "category": "Books", "condition": "Good"},
    {"key": "p_kettle", "owner": "priya", "title": "Electric kettle", "emoji": "🫖", "bg": "#f3e8ff",
     "description": "Works great, upgraded to a new one.", "category": "Home", "condition": "Good"},
    {"key": "p_puzzle", "owner": "priya", "title": "1000-piece puzzle", "emoji": "🧩", "bg": "#e0e7ff",
     "description": "All pieces present (I counted!).", "category": "Games", "condition": "Good"},
]

# (user, item they like). Demo <-> Maya and Demo <-> Jordan like each other's items,
# so they show up as mutual matches; the rest give the demo's items some likes.
LIKES = [
    ("demo", "m_monstera"),
    ("maya", "d_plant"),
    ("demo", "j_calc"),
    ("jordan", "d_headphones"),
    ("sam", "d_lamp"),
    ("priya", "d_jacket"),
]

# (user1, user2, item1 from user1, item2 from user2, status)
EXCHANGES = [
    ("demo", "priya", "d_jacket", "p_books", "pending"),
    ("demo", "sam", "d_mug", "s_bottle", "completed"),
]


# ---- Reset ----

def remove_existing():
    seed_users = list(users_col.find({"demo_seed": True}, {"_id": 1}))
    ids = [u["_id"] for u in seed_users]
    id_strs = [str(i) for i in ids]
    if not ids:
        return

    # Likes the demo users left on real users' items: take them back out, fixing the counts.
    for item in items_col.find({"likes": {"$in": id_strs}, "user_id": {"$nin": ids}}):
        n = sum(1 for liker in item["likes"] if liker in id_strs)
        items_col.update_one(
            {"_id": item["_id"]},
            {"$pull": {"likes": {"$in": id_strs}}, "$inc": {"likes_count": -n}},
        )
        users_col.update_one({"_id": item["user_id"]}, {"$inc": {"stats.likes_received": -n}})

    for f in images_fs.find({"uploaded_by": {"$in": id_strs}}):
        images_fs.delete(f._id)

    exchanges_col.delete_many({"$or": [{"user1_id": {"$in": ids}}, {"user2_id": {"$in": ids}}]})
    items_col.delete_many({"user_id": {"$in": ids}})
    users_col.delete_many({"_id": {"$in": ids}})


def _email(u):
    return u.get("email", f"{u['key']}@greenswap.example")


def check_no_clashes():
    """Stop before touching anything if a real account already uses a demo email/username."""
    for u in USERS:
        clash = users_col.find_one({
            "demo_seed": {"$ne": True},
            "$or": [{"email": _email(u)}, {"username": u["username"]}],
        })
        if clash:
            raise SystemExit(f"A real user already has the email or username of {u['key']!r}; aborting.")


def create_fresh():
    user_ids = {}
    for u in USERS:
        doc = {
            "username": u["username"],
            # Only the demo account can be signed into; the neighbours get random passwords.
            "email": _email(u),
            "password_hash": generate_password_hash(u.get("password") or secrets.token_urlsafe(32)),
            "profile": {
                "bio": u["bio"],
                "location": u["location"],
                "avatar": avatar_image(u["username"][0], u["color"]),
            },
            "stats": {"items_posted": 0, "items_exchanged": 0, "likes_received": 0, "rating": u["rating"]},
            "demo_seed": True,
            "is_demo": u["key"] == "demo",
        }
        user_ids[u["key"]] = users_col.insert_one(doc).inserted_id

    item_ids = {}
    for i, it in enumerate(ITEMS):
        created = NOW - timedelta(hours=6 * (len(ITEMS) - i))
        owner = USERS[[u["key"] for u in USERS].index(it["owner"])]
        doc = {
            "user_id": user_ids[it["owner"]],
            "title": it["title"],
            "description": it["description"],
            "category": it["category"],
            "condition": it["condition"],
            "location": owner["location"],
            "images": [item_image(it["emoji"], it["bg"])],
            "status": "available",
            "created_at": created,
            "updated_at": created,
            "likes": [],
            "likes_count": 0,
        }
        item_ids[it["key"]] = items_col.insert_one(doc).inserted_id

    for user_key, item_key in LIKES:
        items_col.update_one(
            {"_id": item_ids[item_key]},
            {"$push": {"likes": str(user_ids[user_key])}, "$inc": {"likes_count": 1}},
        )

    for u1, u2, i1, i2, status in EXCHANGES:
        created = NOW - timedelta(days=3 if status == "completed" else 1)
        exchanges_col.insert_one({
            "user1_id": user_ids[u1],
            "user2_id": user_ids[u2],
            "item1_id": item_ids[i1],
            "item2_id": item_ids[i2],
            "status": status,
            "created_at": created,
            "updated_at": created,
            "messages": [],
            "completion_date": created + timedelta(days=1) if status == "completed" else None,
        })
        if status == "completed":
            items_col.update_many({"_id": {"$in": [item_ids[i1], item_ids[i2]]}}, {"$set": {"status": "exchanged"}})

    # Stats that match the data above.
    for key, uid in user_ids.items():
        owned = list(items_col.find({"user_id": uid}, {"likes_count": 1}))
        exchanged = exchanges_col.count_documents({
            "status": "completed", "$or": [{"user1_id": uid}, {"user2_id": uid}],
        })
        users_col.update_one({"_id": uid}, {"$set": {
            "stats.items_posted": len(owned),
            "stats.likes_received": sum(i.get("likes_count", 0) for i in owned),
            "stats.items_exchanged": exchanged,
        }})

    return user_ids


def main():
    check_no_clashes()
    remove_existing()
    user_ids = create_fresh()
    print(f"Demo data ready: {len(user_ids)} users, {len(ITEMS)} items, {len(EXCHANGES)} exchanges.")
    print(f"Sign in with  {DEMO_EMAIL}  /  {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
