# utils.py — FreshGuard AI: Database, Analytics & Utility Layer
# SQLite-backed multi-user food inventory with waste tracking & sustainability scoring

import sqlite3
import hashlib
import os
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Tuple

DB_PATH = "freshguard.db"

# ─────────────────────────────────────────────
# CONNECTION & SCHEMA
# ─────────────────────────────────────────────

def connect_db() -> sqlite3.Connection:
    """Return a sqlite3 connection with row_factory enabled."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def create_tables():
    """Create all tables if they don't already exist."""
    conn = connect_db()
    c = conn.cursor()

    # Users
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    UNIQUE NOT NULL,
            password_hash TEXT    NOT NULL,
            family_group  TEXT    DEFAULT NULL,
            created_at    TEXT    DEFAULT (datetime('now'))
        )
    """)

    # Food inventory
    c.execute("""
        CREATE TABLE IF NOT EXISTS food_items (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id       INTEGER NOT NULL,
            food_name     TEXT    NOT NULL,
            category      TEXT    NOT NULL,
            storage_type  TEXT    NOT NULL,
            expiry_date   TEXT    NOT NULL,
            quantity      REAL    DEFAULT 1,
            unit          TEXT    DEFAULT 'item',
            barcode       TEXT    DEFAULT NULL,
            image_path    TEXT    DEFAULT NULL,
            added_date    TEXT    DEFAULT (date('now')),
            status        TEXT    DEFAULT 'active',
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Waste / consumption log
    c.execute("""
        CREATE TABLE IF NOT EXISTS waste_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            food_name   TEXT    NOT NULL,
            category    TEXT    NOT NULL,
            quantity    REAL    DEFAULT 1,
            unit        TEXT    DEFAULT 'item',
            was_wasted  INTEGER DEFAULT 0,   -- 1 = wasted, 0 = consumed
            logged_at   TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Usage behaviour (per food item lifecycle)
    c.execute("""
        CREATE TABLE IF NOT EXISTS behaviour_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            food_name   TEXT    NOT NULL,
            category    TEXT    NOT NULL,
            storage     TEXT,
            added_date  TEXT,
            expiry_date TEXT,
            used_date   TEXT,
            days_left   INTEGER,
            was_wasted  INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()


# ─────────────────────────────────────────────
# AUTH
# ─────────────────────────────────────────────

def _hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def create_user(username: str, password: str, family_group: str = None) -> Tuple[bool, str]:
    """
    Register a new user.
    Returns (success: bool, message: str).
    """
    conn = connect_db()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, family_group) VALUES (?, ?, ?)",
            (username.strip(), _hash(password), family_group)
        )
        conn.commit()
        return True, "Account created successfully! 🎉"
    except sqlite3.IntegrityError:
        return False, "Username already exists. Please choose another."
    finally:
        conn.close()


def login_user(username: str, password: str) -> Optional[Dict]:
    """
    Authenticate a user.
    Returns user dict on success, None on failure.
    """
    conn = connect_db()
    row = conn.execute(
        "SELECT * FROM users WHERE username = ? AND password_hash = ?",
        (username.strip(), _hash(password))
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_family_members(family_group: str) -> List[Dict]:
    """Return all users sharing the same family_group."""
    if not family_group:
        return []
    conn = connect_db()
    rows = conn.execute(
        "SELECT id, username FROM users WHERE family_group = ?", (family_group,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────
# FOOD INVENTORY
# ─────────────────────────────────────────────

def add_food_item(
    user_id: int,
    food_name: str,
    category: str,
    storage_type: str,
    expiry_date: str,
    quantity: float = 1,
    unit: str = "item",
    barcode: str = None,
    image_path: str = None,
) -> int:
    """
    Insert a new food item.  Returns the new row id.
    """
    conn = connect_db()
    cur = conn.execute(
        """INSERT INTO food_items
           (user_id, food_name, category, storage_type, expiry_date,
            quantity, unit, barcode, image_path)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, food_name, category, storage_type, expiry_date,
         quantity, unit, barcode, image_path)
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def get_food_items(user_id: int, include_family: bool = False, family_group: str = None) -> List[Dict]:
    """
    Retrieve active food items for a user (and optionally their family).
    Adds a computed `days_remaining` field.
    """
    conn = connect_db()
    if include_family and family_group:
        members = get_family_members(family_group)
        ids     = tuple(m["id"] for m in members) or (user_id,)
        placeholders = ",".join("?" * len(ids))
        rows = conn.execute(
            f"SELECT * FROM food_items WHERE user_id IN ({placeholders}) AND status='active' ORDER BY expiry_date",
            ids
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM food_items WHERE user_id = ? AND status='active' ORDER BY expiry_date",
            (user_id,)
        ).fetchall()
    conn.close()

    today = date.today()
    items = []
    for r in rows:
        d = dict(r)
        try:
            exp = datetime.strptime(d["expiry_date"], "%Y-%m-%d").date()
            d["days_remaining"] = (exp - today).days
        except Exception:
            d["days_remaining"] = 0
        items.append(d)
    return items


def delete_item(item_id: int, user_id: int, was_wasted: bool = False):
    """
    Mark a food item as consumed/wasted, log it, and remove from active inventory.
    """
    conn = connect_db()
    row = conn.execute(
        "SELECT * FROM food_items WHERE id = ? AND user_id = ?", (item_id, user_id)
    ).fetchone()

    if row:
        r = dict(row)
        # Log to waste_log
        conn.execute(
            """INSERT INTO waste_log (user_id, food_name, category, quantity, unit, was_wasted)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, r["food_name"], r["category"], r["quantity"], r["unit"], int(was_wasted))
        )
        # Log to behaviour
        today = date.today()
        try:
            exp  = datetime.strptime(r["expiry_date"], "%Y-%m-%d").date()
            left = (exp - today).days
        except Exception:
            left = 0
        conn.execute(
            """INSERT INTO behaviour_log
               (user_id, food_name, category, storage, added_date, expiry_date, used_date, days_left, was_wasted)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (user_id, r["food_name"], r["category"], r["storage_type"],
             r["added_date"], r["expiry_date"], str(today), left, int(was_wasted))
        )
        # Archive
        conn.execute(
            "UPDATE food_items SET status='removed' WHERE id=?", (item_id,)
        )
        conn.commit()
    conn.close()


# ─────────────────────────────────────────────
# EXPIRY ALERTS
# ─────────────────────────────────────────────

def get_expiry_alerts(user_id: int, warn_days: int = 3) -> List[Dict]:
    """Return items expiring within `warn_days` days (or already expired)."""
    items = get_food_items(user_id)
    return [i for i in items if i["days_remaining"] <= warn_days]


def classify_freshness(days_remaining: int) -> str:
    """Return 'urgent' | 'warning' | 'fresh' based on days left."""
    if days_remaining <= 1:
        return "urgent"
    elif days_remaining <= 3:
        return "warning"
    else:
        return "fresh"


# ─────────────────────────────────────────────
# WASTE ANALYTICS
# ─────────────────────────────────────────────

def get_waste_stats(user_id: int) -> Dict:
    """Aggregate waste statistics for analytics dashboard."""
    conn = connect_db()
    rows = conn.execute(
        "SELECT * FROM waste_log WHERE user_id = ?", (user_id,)
    ).fetchall()
    conn.close()

    logs = [dict(r) for r in rows]
    if not logs:
        return {
            "total_items":    0,
            "wasted_items":   0,
            "consumed_items": 0,
            "waste_pct":      0.0,
            "by_category":    {},
            "most_wasted":    "—",
            "total_quantity_wasted": 0,
        }

    wasted   = [l for l in logs if l["was_wasted"]]
    consumed = [l for l in logs if not l["was_wasted"]]

    # Waste by category
    by_cat: Dict[str, int] = {}
    for l in wasted:
        by_cat[l["category"]] = by_cat.get(l["category"], 0) + 1

    # Most wasted individual food
    wasted_names: Dict[str, int] = {}
    for l in wasted:
        wasted_names[l["food_name"]] = wasted_names.get(l["food_name"], 0) + 1
    most_wasted = max(wasted_names, key=wasted_names.get) if wasted_names else "—"

    total = len(logs)
    return {
        "total_items":           total,
        "wasted_items":          len(wasted),
        "consumed_items":        len(consumed),
        "waste_pct":             round(len(wasted) / total * 100, 1) if total else 0,
        "by_category":           by_cat,
        "most_wasted":           most_wasted,
        "total_quantity_wasted": sum(l["quantity"] for l in wasted),
    }


# ─────────────────────────────────────────────
# SUSTAINABILITY SCORE
# ─────────────────────────────────────────────

def calculate_sustainability_score(user_id: int) -> Dict:
    """
    Score 0–100 based on consumption vs waste ratio.
    Returns score, label, message and kg_saved estimate.
    """
    stats = get_waste_stats(user_id)
    total = stats["total_items"]

    if total == 0:
        return {"score": 50, "label": "Getting Started 🌱", "message": "Add items to start tracking!", "kg_saved": 0.0}

    consumed_pct = 100 - stats["waste_pct"]
    score = int(consumed_pct)

    # Bonus for using items before expiry (from behaviour log)
    conn = connect_db()
    early_use = conn.execute(
        "SELECT COUNT(*) FROM behaviour_log WHERE user_id=? AND was_wasted=0 AND days_left > 0",
        (user_id,)
    ).fetchone()[0]
    conn.close()
    score = min(100, score + min(10, early_use))

    # Kg saved estimate: avg 0.3 kg per consumed item
    kg_saved = round(stats["consumed_items"] * 0.3, 1)

    if score >= 90:
        label   = "Eco Champion 🏆"
        message = f"Incredible! You saved ~{kg_saved} kg of food! Keep it up!"
    elif score >= 75:
        label   = "Green Guardian 🌿"
        message = f"Great job! You saved ~{kg_saved} kg of food this month."
    elif score >= 55:
        label   = "Mindful Consumer 🌱"
        message = f"Good progress! You saved ~{kg_saved} kg. Aim to reduce waste further."
    elif score >= 35:
        label   = "Learning Mode 📚"
        message = "You're on the right track. Try using items before they expire."
    else:
        label   = "Needs Attention ⚠️"
        message = "High waste detected. Check expiry alerts regularly!"

    return {"score": score, "label": label, "message": message, "kg_saved": kg_saved}


# ─────────────────────────────────────────────
# USER BEHAVIOUR LEARNING
# ─────────────────────────────────────────────

def get_frequently_wasted(user_id: int, top_n: int = 5) -> List[Dict]:
    """Return the top N most frequently wasted food items."""
    conn = connect_db()
    rows = conn.execute(
        """SELECT food_name, category, COUNT(*) as waste_count
           FROM waste_log WHERE user_id=? AND was_wasted=1
           GROUP BY food_name ORDER BY waste_count DESC LIMIT ?""",
        (user_id, top_n)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_frequently_consumed(user_id: int, top_n: int = 5) -> List[Dict]:
    """Return the top N most frequently consumed food items."""
    conn = connect_db()
    rows = conn.execute(
        """SELECT food_name, category, COUNT(*) as use_count
           FROM waste_log WHERE user_id=? AND was_wasted=0
           GROUP BY food_name ORDER BY use_count DESC LIMIT ?""",
        (user_id, top_n)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_smart_shopping_suggestions(user_id: int) -> List[str]:
    """
    Suggest items to buy based on:
    - Frequently consumed (stock up)
    - Avoid frequently wasted
    """
    consumed = get_frequently_consumed(user_id, 8)
    wasted   = {w["food_name"] for w in get_frequently_wasted(user_id, 5)}

    suggestions = []
    for item in consumed:
        if item["food_name"] not in wasted:
            suggestions.append(item["food_name"])

    # Pad with generic staples if list is short
    staples = ["Milk", "Eggs", "Bread", "Apples", "Spinach", "Yogurt", "Carrots"]
    for s in staples:
        if s not in suggestions and s not in wasted:
            suggestions.append(s)
        if len(suggestions) >= 8:
            break

    return suggestions[:8]


def get_weekly_waste_summary(user_id: int) -> Dict:
    """Waste stats for the last 7 days."""
    conn = connect_db()
    rows = conn.execute(
        """SELECT food_name, category, was_wasted, quantity, logged_at
           FROM waste_log WHERE user_id=?
           AND date(logged_at) >= date('now', '-7 days')""",
        (user_id,)
    ).fetchall()
    conn.close()

    logs    = [dict(r) for r in rows]
    wasted  = [l for l in logs if l["was_wasted"]]
    consumed = [l for l in logs if not l["was_wasted"]]
    return {
        "period":         "Last 7 days",
        "wasted_count":   len(wasted),
        "consumed_count": len(consumed),
        "wasted_items":   [w["food_name"] for w in wasted],
    }


# ─────────────────────────────────────────────
# BARCODE / OpenFoodFacts HELPER
# ─────────────────────────────────────────────

import requests

def lookup_barcode(barcode: str) -> Optional[Dict]:
    """
    Query OpenFoodFacts API for product info.
    Returns dict with 'name' and 'category', or None if not found.
    """
    try:
        url      = f"https://world.openfoodfacts.org/api/v0/product/{barcode}.json"
        response = requests.get(url, timeout=5)
        data     = response.json()
        if data.get("status") == 1:
            product  = data.get("product", {})
            name     = product.get("product_name", "").strip() or None
            category = (product.get("categories", "").split(",")[0].strip()
                        if product.get("categories") else None)
            return {"name": name, "category": category}
    except Exception:
        pass
    return None


# ─────────────────────────────────────────────
# RECIPE SUGGESTIONS (rule-based)
# ─────────────────────────────────────────────

RECIPE_DB = {
    "Milk": [
        {"name": "Creamy Oatmeal", "emoji": "🥣",
         "ingredients": ["Milk", "Oats", "Honey", "Banana"],
         "steps": [
             "Bring 1 cup of milk to a gentle boil in a saucepan.",
             "Stir in ½ cup of rolled oats and reduce heat to medium.",
             "Cook for 5 minutes, stirring occasionally, until thick.",
             "Sweeten with 1 tsp honey and top with sliced banana.",
             "Serve warm and enjoy!"
         ]},
        {"name": "Milk Pancakes", "emoji": "🥞",
         "ingredients": ["Milk", "Eggs", "Flour", "Butter"],
         "steps": [
             "Whisk 1 cup flour, 1 tbsp sugar, 1 tsp baking powder in a bowl.",
             "Add 1 cup milk, 1 egg, and 2 tbsp melted butter. Mix until smooth.",
             "Heat a non-stick pan over medium heat and lightly grease.",
             "Pour ¼ cup batter per pancake, cook until bubbles form (~2 min), flip.",
             "Serve with maple syrup or fresh fruit!"
         ]},
    ],
    "Eggs": [
        {"name": "Classic Omelette", "emoji": "🍳",
         "ingredients": ["Eggs", "Cheese", "Onions", "Bell pepper"],
         "steps": [
             "Beat 3 eggs with a pinch of salt and pepper in a bowl.",
             "Dice ¼ onion and ½ bell pepper. Sauté in butter for 2 minutes.",
             "Pour eggs over the veggies. Cook on medium-low without stirring.",
             "When edges set, sprinkle grated cheese on one half.",
             "Fold and slide onto a plate. Serve immediately!"
         ]},
        {"name": "Egg Fried Rice", "emoji": "🍚",
         "ingredients": ["Eggs", "Rice", "Soy sauce", "Carrots"],
         "steps": [
             "Cook 1 cup rice and let it cool (day-old rice works best).",
             "Scramble 2 eggs in a hot wok with a little oil, set aside.",
             "Stir-fry diced carrots and any veggies for 3 minutes.",
             "Add cold rice, breaking up clumps. Stir-fry on high heat.",
             "Mix in scrambled eggs and drizzle with 2 tbsp soy sauce. Serve hot!"
         ]},
    ],
    "Chicken": [
        {"name": "Garlic Butter Chicken", "emoji": "🍗",
         "ingredients": ["Chicken", "Butter", "Garlic", "Herbs"],
         "steps": [
             "Season chicken pieces with salt, pepper, and paprika.",
             "Heat 2 tbsp butter in a pan over medium-high heat.",
             "Sear chicken for 5–6 minutes per side until golden.",
             "Add 4 minced garlic cloves and fresh thyme. Baste chicken with the butter.",
             "Rest for 5 minutes, then serve with vegetables or rice!"
         ]},
        {"name": "Chicken Soup", "emoji": "🍲",
         "ingredients": ["Chicken", "Carrots", "Onions", "Celery"],
         "steps": [
             "In a large pot, combine chicken pieces, quartered onion, and 6 cups water.",
             "Bring to a boil, skim off foam. Reduce heat and simmer 20 minutes.",
             "Add sliced carrots and celery. Season with salt and pepper.",
             "Simmer 15 more minutes until vegetables are tender.",
             "Remove chicken, shred the meat, return to pot. Serve hot!"
         ]},
    ],
    "Spinach": [
        {"name": "Spinach Pasta", "emoji": "🍝",
         "ingredients": ["Spinach", "Pasta", "Garlic", "Olive oil"],
         "steps": [
             "Cook 200g pasta in salted boiling water until al dente. Reserve ½ cup pasta water.",
             "In a large pan, heat 3 tbsp olive oil. Sauté 3 minced garlic cloves until fragrant.",
             "Add 2 cups fresh spinach. Toss until just wilted (1–2 minutes).",
             "Add drained pasta and a splash of pasta water. Toss well.",
             "Season with salt, pepper, and chili flakes. Top with Parmesan!"
         ]},
    ],
    "Apples": [
        {"name": "Apple Cinnamon Oatmeal", "emoji": "🍏",
         "ingredients": ["Apples", "Oats", "Cinnamon", "Honey"],
         "steps": [
             "Dice 1 apple and cook with ¼ tsp cinnamon and 1 tsp honey in a small pan for 3 min.",
             "Cook ½ cup oats in 1 cup water/milk according to package.",
             "Top oatmeal with the warm spiced apple mixture.",
             "Add a drizzle of honey and a pinch of cinnamon on top.",
             "Serve warm — perfect for a cozy breakfast!"
         ]},
    ],
    "Tomatoes": [
        {"name": "Tomato Bruschetta", "emoji": "🍅",
         "ingredients": ["Tomatoes", "Bread", "Garlic", "Basil"],
         "steps": [
             "Dice 3 ripe tomatoes. Mix with 1 minced garlic clove, salt, and olive oil.",
             "Add fresh basil leaves, torn by hand. Let marinate 10 minutes.",
             "Toast slices of crusty bread until golden.",
             "Rub each toast with a halved raw garlic clove.",
             "Spoon tomato mixture on top. Drizzle with extra olive oil and serve!"
         ]},
    ],
    "Bananas": [
        {"name": "Banana Smoothie", "emoji": "🍌",
         "ingredients": ["Bananas", "Milk", "Honey", "Ice"],
         "steps": [
             "Peel and slice 2 ripe bananas. Freeze for 30 minutes for a creamier result.",
             "Add bananas, 1 cup milk, and 1 tsp honey to a blender.",
             "Add a handful of ice cubes.",
             "Blend on high until completely smooth and creamy.",
             "Pour into glasses and enjoy immediately!"
         ]},
    ],
    "Bread": [
        {"name": "French Toast", "emoji": "🍞",
         "ingredients": ["Bread", "Eggs", "Milk", "Cinnamon"],
         "steps": [
             "Whisk 2 eggs, ¼ cup milk, ½ tsp cinnamon, and 1 tsp vanilla together.",
             "Dip bread slices into the egg mixture, coating both sides well.",
             "Heat butter in a pan over medium heat until foamy.",
             "Cook bread for 2–3 minutes per side until golden brown.",
             "Serve with maple syrup, powdered sugar, or fresh berries!"
         ]},
    ],
    "Cheese": [
        {"name": "Grilled Cheese Sandwich", "emoji": "🧀",
         "ingredients": ["Cheese", "Bread", "Butter"],
         "steps": [
             "Butter one side of each bread slice generously.",
             "Place a slice butter-side down in a cold pan.",
             "Add 2 slices of cheese. Top with second bread slice, butter-side up.",
             "Cook over medium-low heat for 3–4 minutes until bottom is golden.",
             "Flip carefully and cook 2–3 more minutes. Serve immediately!"
         ]},
    ],
    "Yogurt": [
        {"name": "Yogurt Parfait", "emoji": "🫙",
         "ingredients": ["Yogurt", "Granola", "Strawberries", "Honey"],
         "steps": [
             "Layer ½ cup yogurt at the bottom of a glass or bowl.",
             "Add a handful of granola for crunch.",
             "Top with sliced fresh strawberries or any fruit.",
             "Drizzle 1 tsp honey over the top.",
             "Repeat layers if desired. Serve immediately or refrigerate overnight!"
         ]},
    ],
}

DEFAULT_RECIPES = [
    {"name": "Simple Stir Fry", "emoji": "🥘",
     "ingredients": ["Mixed vegetables", "Soy sauce", "Garlic", "Oil"],
     "steps": [
         "Heat 2 tbsp oil in a wok or large pan over high heat.",
         "Add minced garlic and stir for 30 seconds until fragrant.",
         "Add your expiring vegetables, cut into bite-sized pieces.",
         "Stir-fry on high heat for 4–5 minutes, keeping veggies crisp.",
         "Splash with soy sauce, toss, and serve over rice!"
     ]},
    {"name": "Veggie Soup", "emoji": "🍵",
     "ingredients": ["Any vegetables", "Broth", "Herbs", "Garlic"],
     "steps": [
         "Chop all your expiring vegetables into rough chunks.",
         "Sauté onion and garlic in a large pot with olive oil for 2 minutes.",
         "Add vegetables and cover with 4 cups vegetable or chicken broth.",
         "Bring to a boil, then simmer 20 minutes until tender.",
         "Season with salt, pepper, and fresh herbs. Serve with crusty bread!"
     ]},
]


def get_recipe_suggestions(expiring_items: List[Dict]) -> List[Dict]:
    """
    Return recipe suggestions based on expiring food items.
    Prioritises items expiring soonest.
    """
    suggestions = []
    seen_names  = set()

    sorted_items = sorted(expiring_items, key=lambda x: x.get("days_remaining", 99))

    for item in sorted_items:
        food = item["food_name"]
        for key, recipes in RECIPE_DB.items():
            if key.lower() in food.lower() or food.lower() in key.lower():
                for recipe in recipes:
                    if recipe["name"] not in seen_names:
                        suggestions.append({**recipe, "uses": food})
                        seen_names.add(recipe["name"])

    if not suggestions:
        suggestions = DEFAULT_RECIPES[:2]

    return suggestions[:6]


# ─────────────────────────────────────────────
# SAMPLE DATA SEEDING
# ─────────────────────────────────────────────

def seed_demo_data(user_id: int):
    """Insert realistic sample food items for demo experience."""
    today    = date.today()
    items = [
        ("Milk",        "Dairy",      "fridge",  today + timedelta(days=2),  1,   "litre"),
        ("Bread",       "Bakery",     "room",     today + timedelta(days=1),  1,   "loaf"),
        ("Chicken",     "Meat",       "fridge",  today + timedelta(days=3),  500, "g"),
        ("Apples",      "Fruits",     "room",     today + timedelta(days=5),  6,   "pieces"),
        ("Spinach",     "Vegetables", "fridge",  today + timedelta(days=2),  1,   "bag"),
        ("Yogurt",      "Dairy",      "fridge",  today + timedelta(days=4),  2,   "cups"),
        ("Eggs",        "Dairy",      "fridge",  today + timedelta(days=14), 12,  "pieces"),
        ("Cheese",      "Dairy",      "fridge",  today + timedelta(days=10), 200, "g"),
        ("Tomatoes",    "Vegetables", "room",     today + timedelta(days=4),  4,   "pieces"),
        ("Bananas",     "Fruits",     "room",     today + timedelta(days=3),  5,   "pieces"),
        ("Rice",        "Packaged",   "room",     today + timedelta(days=180),1,   "kg"),
        ("Butter",      "Dairy",      "fridge",  today + timedelta(days=30), 250, "g"),
        ("Carrots",     "Vegetables", "fridge",  today + timedelta(days=20), 1,   "kg"),
        ("Orange Juice","Beverages",  "fridge",  today + timedelta(days=5),  1,   "litre"),
        ("Pasta",       "Packaged",   "room",     today + timedelta(days=365),500, "g"),
    ]

    conn = connect_db()
    # Only seed if user has no items
    existing = conn.execute(
        "SELECT COUNT(*) FROM food_items WHERE user_id=? AND status='active'", (user_id,)
    ).fetchone()[0]

    if existing == 0:
        for name, cat, storage, exp_date, qty, unit in items:
            conn.execute(
                """INSERT INTO food_items (user_id, food_name, category, storage_type, expiry_date, quantity, unit)
                   VALUES (?,?,?,?,?,?,?)""",
                (user_id, name, cat, storage, str(exp_date), qty, unit)
            )
        conn.commit()
    conn.close()


# ─────────────────────────────────────────────
# FOOD TIPS
# ─────────────────────────────────────────────

FOOD_TIPS = [
    "🥛 Store milk at the back of the fridge — it's coldest there!",
    "🍌 Put bananas away from other fruits; they produce ethylene gas that ripens everything faster.",
    "🧅 Never store onions and potatoes together — they make each other spoil faster.",
    "🥬 Wrap leafy greens in a paper towel before refrigerating to absorb moisture.",
    "🍎 Apples can last 6–8 weeks in the fridge — much longer than on the counter!",
    "🥩 Freeze meat in portion sizes so you only thaw what you need.",
    "🍞 Bread stays fresh longer in the freezer — just toast slices directly from frozen.",
    "🧀 Wrap cheese in beeswax wrap or parchment, not plastic, to let it breathe.",
    "🥚 Test egg freshness: place in water — it's fresh if it sinks, bad if it floats!",
    "🍓 Don't wash berries until you're ready to eat them — moisture speeds up mold.",
    "🥕 Carrots last longer when stored in water in the fridge.",
    "🍅 Never refrigerate tomatoes — cold kills their flavour. Store at room temperature!",
    "🥦 Broccoli stays crisp longer when stored upright in a glass of water in the fridge.",
    "🧄 Garlic lasts months stored whole in a cool, dry, dark place — not the fridge!",
    "🫙 Glass containers keep food fresher than plastic ones.",
]

import random

def get_random_tip() -> str:
    return random.choice(FOOD_TIPS)


# Initialise DB on import
create_tables()
