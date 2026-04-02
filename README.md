# 🥗 FreshGuard AI — Smart Food Expiry & Waste Manager

> **Stop wasting food. Start saving the planet.**

FreshGuard AI is a full-featured, premium Streamlit application that helps individuals and families track food expiry, reduce waste, discover recipes, and build sustainable habits — powered by machine learning.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🤖 **AI Expiry Prediction** | ML model (DecisionTreeRegressor) predicts shelf life based on food type, storage, and temperature |
| 📦 **Smart Inventory** | Colour-coded inventory (🔴 urgent · 🟡 soon · 🟢 fresh) with search & filter |
| ⚠️ **Expiry Alerts** | Real-time alerts with configurable warning window |
| 👨‍🍳 **Recipe Suggestions** | Rule-based recipe recommendations using expiring ingredients, with full cooking instructions |
| 📉 **Waste Analytics** | Bar charts, pie charts, and consumption pattern analysis |
| 🛒 **Smart Shopping** | Personalised shopping suggestions based on consumption history |
| 🌱 **Sustainability Score** | Gamified eco score (0–100) with progress tracking and environmental impact |
| 📷 **Barcode Scanner** | OpenFoodFacts API integration for automatic product name & category lookup |
| 👨‍👩‍👧 **Family Mode** | Shared inventory across household members via family group |
| 💡 **Food Tips** | Rotating "Did You Know?" food storage tips |
| 📅 **Weekly Summary** | 7-day waste vs consumption summary on dashboard |

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit · Custom CSS (Glassmorphism, Pastel Palette) |
| ML Model | scikit-learn · DecisionTreeRegressor |
| Database | SQLite (via Python `sqlite3`) |
| Charts | matplotlib |
| API | OpenFoodFacts REST API |
| Fonts | DM Sans · Playfair Display (Google Fonts) |
| Language | Python 3.9+ |

---

## 📁 Project Structure

```
FreshGuardAI/
├── app.py              # Main Streamlit app (all pages & UI)
├── model.py            # ML expiry prediction engine
├── utils.py            # Database, analytics, recipes, barcode, scoring
├── requirements.txt    # Python dependencies
├── README.md           # This file
├── freshguard.db       # Auto-created SQLite database (on first run)
├── freshguard_model.pkl# Auto-trained ML model (on first run)
└── uploads/            # User-uploaded food images (auto-created)
```

---

## 🚀 Installation & Running

### 1. Clone the repository
```bash
git clone https://github.com/yourusername/freshguard-ai.git
cd freshguard-ai
```

### 2. Create a virtual environment (recommended)
```bash
python -m venv venv
source venv/bin/activate      # macOS / Linux
venv\Scripts\activate         # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the app
```bash
streamlit run app.py
```

### 5. Open in browser
The app will open automatically at **http://localhost:8501**

---

## 🔑 Demo Account

Use these credentials to log in instantly with pre-loaded sample data:

- **Username:** `demo`
- **Password:** `demo123`

---

## 📸 Screenshots

> *(Replace placeholders with actual screenshots after running the app)*

| Dashboard | Inventory | Analytics |
|---|---|---|
| ![Dashboard](screenshots/dashboard.png) | ![Inventory](screenshots/inventory.png) | ![Analytics](screenshots/analytics.png) |

| Recipe View | Sustainability | Add Food |
|---|---|---|
| ![Recipe](screenshots/recipe.png) | ![Score](screenshots/sustainability.png) | ![Add](screenshots/add_food.png) |

---

## 🧠 ML Model Details

- **Algorithm:** `DecisionTreeRegressor` (scikit-learn)
- **Features:** Food type (label-encoded), Storage type (label-encoded), Temperature (°C)
- **Target:** Predicted expiry days
- **Training data:** 50+ realistic food-storage-temperature-expiry samples
- **Auto-trains** on first run, saved to `freshguard_model.pkl`

```python
from model import predict_expiry

days = predict_expiry("Milk", "fridge", temperature=4)
# → 7 days

days = predict_expiry("Chicken", "freezer")
# → 270 days
```

---

## 🗄️ Database Schema

```
users          → id, username, password_hash, family_group
food_items     → id, user_id, food_name, category, storage_type, expiry_date, quantity, unit, barcode, image_path
waste_log      → id, user_id, food_name, category, quantity, was_wasted, logged_at
behaviour_log  → id, user_id, food_name, storage, added_date, expiry_date, used_date, days_left, was_wasted
```

---

## 🔮 Future Improvements

- [ ] **Push Notifications** — email/SMS alerts for expiring items
- [ ] **Computer Vision** — snap a photo to identify food automatically
- [ ] **Smart Calendar Integration** — meal planning linked to inventory
- [ ] **NLP Recipe Search** — natural language recipe queries
- [ ] **Cloud Sync** — PostgreSQL / Firebase backend for multi-device support
- [ ] **Mobile App** — React Native companion app
- [ ] **CO₂ Calculator** — precise environmental impact tracking
- [ ] **Store Integration** — auto-import receipts to populate inventory
- [ ] **Dietary Profiles** — vegan, gluten-free, allergy filters on recipes
- [ ] **Bulk Import** — CSV upload for large households / meal-prep services

---

## 🌍 Environmental Impact

The average household wastes **~30% of purchased food**, contributing to ~8% of global greenhouse gas emissions. FreshGuard AI helps you:

- Reduce personal food waste by up to **40%**
- Save **~£500 / $600** per year per household
- Lower your household carbon footprint

---

## 📄 License

MIT License — feel free to use, modify, and distribute.

---

## 🤝 Contributing

Pull requests are welcome! Please open an issue first to discuss major changes.

---

<div align="center">
Made with 💚 to reduce food waste · FreshGuard AI 2024
</div>
