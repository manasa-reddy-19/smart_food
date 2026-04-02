# app.py — FreshGuard AI: Smart Food Expiry & Waste Manager
# Run with: streamlit run app.py

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from datetime import date, timedelta, datetime
import os
import random

# ── Local modules ─────────────────────────────
from model import predict_expiry, train_model, get_known_foods
from utils import (
    create_tables, create_user, login_user, seed_demo_data,
    add_food_item, get_food_items, delete_item,
    get_expiry_alerts, classify_freshness,
    get_waste_stats, calculate_sustainability_score,
    get_frequently_wasted, get_frequently_consumed,
    get_smart_shopping_suggestions, get_weekly_waste_summary,
    get_recipe_suggestions, lookup_barcode, get_random_tip,
)

# ── Page config ───────────────────────────────
st.set_page_config(
    page_title="FreshGuard AI",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# GLOBAL CSS — Premium Pastel Glassmorphism UI
# ─────────────────────────────────────────────
st.markdown("""
<style>
/* ── Google Fonts ── */
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,400;0,9..40,600;0,9..40,700;1,9..40,400&family=Playfair+Display:wght@700&display=swap');

/* ── Reset & Base ── */
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}
.stApp {
    background: linear-gradient(135deg,
        #f0fdf4 0%, #e0f2fe 25%, #fdf4ff 50%,
        #fff7ed 75%, #f0fdf4 100%);
    background-attachment: fixed;
    min-height: 100vh;
}

/* ── Hide Streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1rem; padding-bottom: 2rem; }

/* ── Animated blobs ── */
.blob {
    position: fixed;
    border-radius: 50%;
    filter: blur(80px);
    opacity: 0.18;
    animation: drift 12s ease-in-out infinite alternate;
    pointer-events: none;
    z-index: 0;
}
.blob-1 { width:420px; height:420px; background:#86efac; top:-100px; left:-100px; animation-delay:0s; }
.blob-2 { width:300px; height:300px; background:#a5f3fc; top:40%; right:-80px; animation-delay:3s; }
.blob-3 { width:250px; height:250px; background:#f9a8d4; bottom:0; left:30%; animation-delay:6s; }
@keyframes drift {
    from { transform: translate(0,0) scale(1); }
    to   { transform: translate(30px, 20px) scale(1.08); }
}

/* ── Glass card ── */
.glass-card {
    background: rgba(255,255,255,0.72);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(255,255,255,0.85);
    border-radius: 20px;
    padding: 1.5rem 1.8rem;
    margin-bottom: 1rem;
    box-shadow: 0 4px 24px rgba(0,0,0,0.07);
    transition: box-shadow 0.3s ease, transform 0.25s ease;
    position: relative;
    z-index: 1;
}
.glass-card:hover {
    box-shadow: 0 8px 36px rgba(0,0,0,0.12);
    transform: translateY(-2px);
}

/* ── Metric cards ── */
.metric-row { display: flex; gap: 1rem; margin-bottom: 1rem; flex-wrap: wrap; }
.metric-card {
    flex: 1; min-width: 140px;
    background: rgba(255,255,255,0.8);
    backdrop-filter: blur(12px);
    border-radius: 16px;
    padding: 1.2rem 1rem;
    text-align: center;
    border: 1px solid rgba(255,255,255,0.9);
    box-shadow: 0 2px 16px rgba(0,0,0,0.06);
    transition: transform 0.2s ease;
}
.metric-card:hover { transform: translateY(-3px); }
.metric-value {
    font-family: 'Playfair Display', serif;
    font-size: 2.2rem; font-weight:700;
    background: linear-gradient(135deg, #059669, #0284c7);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    line-height: 1.1;
}
.metric-label { font-size:0.78rem; color:#6b7280; font-weight:600; letter-spacing:.03em; margin-top:.3rem; text-transform: uppercase; }

/* ── Page title ── */
.page-title {
    font-family: 'Playfair Display', serif;
    font-size: 2rem; font-weight:700;
    background: linear-gradient(135deg, #065f46, #0369a1);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    margin-bottom: 0.2rem;
}
.page-subtitle { font-size:0.92rem; color:#6b7280; margin-bottom:1.5rem; }

/* ── Food item cards ── */
.food-card {
    display: flex; align-items: center; justify-content: space-between;
    padding: 0.9rem 1.2rem;
    border-radius: 14px;
    margin-bottom: 0.6rem;
    border: 1px solid rgba(255,255,255,0.8);
    background: rgba(255,255,255,0.75);
    backdrop-filter: blur(10px);
    transition: all 0.2s ease;
}
.food-card:hover { box-shadow: 0 4px 20px rgba(0,0,0,0.1); transform: translateX(3px); }
.food-card.urgent  { border-left: 4px solid #ef4444; background: rgba(254,242,242,0.85); }
.food-card.warning { border-left: 4px solid #f59e0b; background: rgba(255,251,235,0.85); }
.food-card.fresh   { border-left: 4px solid #10b981; background: rgba(240,253,244,0.85); }
.food-name  { font-weight:600; font-size:1rem; color:#111827; }
.food-meta  { font-size:0.8rem; color:#6b7280; margin-top:2px; }
.badge {
    display:inline-block; padding:3px 10px; border-radius:20px;
    font-size:0.72rem; font-weight:700; letter-spacing:.04em;
}
.badge-urgent  { background:#fee2e2; color:#b91c1c; }
.badge-warning { background:#fef3c7; color:#b45309; }
.badge-fresh   { background:#d1fae5; color:#065f46; }

/* ── Alert box ── */
.alert-box {
    background: rgba(254,242,242,0.9);
    border: 1px solid #fca5a5;
    border-left: 4px solid #ef4444;
    border-radius: 12px;
    padding: 0.9rem 1.2rem;
    margin-bottom: 0.6rem;
    font-size:0.9rem; color:#7f1d1d;
}
.alert-box.warn {
    background: rgba(255,251,235,0.9);
    border-color: #fcd34d; border-left-color: #f59e0b;
    color:#78350f;
}

/* ── Score bar ── */
.score-bar-bg {
    background: rgba(229,231,235,0.6);
    border-radius: 99px; height:18px; overflow:hidden; margin:0.6rem 0;
}
.score-bar-fill {
    height:100%; border-radius:99px;
    background: linear-gradient(90deg, #34d399, #059669);
    transition: width 1s ease;
}

/* ── Recipe card ── */
.recipe-card {
    background: rgba(255,255,255,0.82);
    border-radius: 16px;
    padding: 1rem 1.2rem;
    border: 1px solid rgba(255,255,255,0.9);
    box-shadow: 0 2px 12px rgba(0,0,0,0.06);
    margin-bottom:0.8rem;
    transition: all 0.2s ease;
    cursor: pointer;
}
.recipe-card:hover { box-shadow: 0 6px 24px rgba(0,0,0,0.12); transform:translateY(-2px); }
.recipe-title { font-weight:700; font-size:1rem; color:#1f2937; }
.recipe-uses  { font-size:0.78rem; color:#059669; margin-top:2px; }

/* ── Tip box ── */
.tip-box {
    background: linear-gradient(135deg, rgba(209,250,229,0.9), rgba(224,242,254,0.9));
    border-radius: 14px; padding: 1rem 1.2rem;
    border: 1px solid rgba(167,243,208,0.6);
    font-size:0.88rem; color:#065f46; margin-bottom:1rem;
}

/* ── Auth card ── */
.auth-wrap {
    max-width: 440px; margin: 4rem auto;
    background: rgba(255,255,255,0.85);
    backdrop-filter: blur(20px);
    border-radius: 24px; padding: 2.5rem;
    border: 1px solid rgba(255,255,255,0.95);
    box-shadow: 0 8px 40px rgba(0,0,0,0.1);
}
.auth-logo { text-align:center; font-family:'Playfair Display',serif; font-size:2.2rem; margin-bottom:0.5rem; }
.auth-sub  { text-align:center; color:#6b7280; font-size:0.9rem; margin-bottom:1.8rem; }

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: rgba(255,255,255,0.82) !important;
    backdrop-filter: blur(20px);
    border-right: 1px solid rgba(255,255,255,0.9);
}
section[data-testid="stSidebar"] .stRadio label {
    border-radius: 10px; padding: 0.5rem 0.8rem;
    transition: background 0.2s ease;
}
section[data-testid="stSidebar"] .stRadio label:hover {
    background: rgba(16,185,129,0.1);
}

/* ── Buttons ── */
.stButton > button {
    border-radius: 12px !important;
    font-weight: 600 !important;
    transition: all 0.2s ease !important;
    border: none !important;
}
.stButton > button:hover { transform: translateY(-1px); box-shadow: 0 4px 16px rgba(0,0,0,0.12) !important; }

/* ── Inputs ── */
.stTextInput input, .stNumberInput input, .stSelectbox select, .stDateInput input {
    border-radius: 10px !important;
    border: 1.5px solid rgba(209,213,219,0.7) !important;
    background: rgba(255,255,255,0.9) !important;
}

/* ── Animations ── */
@keyframes fadeIn  { from { opacity:0; transform:translateY(10px); } to { opacity:1; transform:translateY(0); } }
.fade-in { animation: fadeIn 0.5s ease forwards; }

/* ── Shopping tag ── */
.shop-tag {
    display:inline-block; margin:4px;
    padding:6px 14px; border-radius:20px;
    background: rgba(209,250,229,0.9);
    color:#065f46; font-size:0.82rem; font-weight:600;
    border: 1px solid rgba(167,243,208,0.8);
    transition: all 0.2s;
}
.shop-tag:hover { background:#a7f3d0; }

/* ── Progress ring stub ── */
.score-ring { text-align:center; margin: 0.5rem 0; }
.score-big  {
    font-family:'Playfair Display',serif; font-size:3.5rem; font-weight:700;
    background:linear-gradient(135deg,#059669,#0284c7);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
}

/* ── Dark mode overrides ── */
@media (prefers-color-scheme: dark) {
    .stApp { background: linear-gradient(135deg,#052e16,#0c1a27,#1a0530,#1c0f05,#052e16) fixed; }
    .glass-card, .food-card, .recipe-card, .metric-card {
        background: rgba(30,41,59,0.75); border-color: rgba(255,255,255,0.1);
    }
    .food-name, .recipe-title { color: #f1f5f9; }
    .food-meta, .metric-label, .page-subtitle { color: #94a3b8; }
    .tip-box { background:rgba(6,78,59,0.4); border-color:rgba(16,185,129,0.3); color:#6ee7b7; }
    section[data-testid="stSidebar"] { background:rgba(15,23,42,0.85) !important; }
}
</style>

<div class="blob blob-1"></div>
<div class="blob blob-2"></div>
<div class="blob blob-3"></div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# SESSION STATE INIT
# ─────────────────────────────────────────────
if "logged_in"   not in st.session_state: st.session_state.logged_in   = False
if "user"        not in st.session_state: st.session_state.user        = None
if "page"        not in st.session_state: st.session_state.page        = "Dashboard"
if "recipe_open" not in st.session_state: st.session_state.recipe_open = None
if "auth_tab"    not in st.session_state: st.session_state.auth_tab    = "Login"

# Ensure DB tables exist
create_tables()

# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def _badge(freshness: str, days: int) -> str:
    icons = {"urgent": "🔴", "warning": "🟡", "fresh": "🟢"}
    labels = {
        "urgent":  "Expires today!" if days <= 0 else f"Expires in {days}d",
        "warning": f"Expires in {days}d",
        "fresh":   f"{days} days left",
    }
    cls = f"badge-{freshness}"
    return f'<span class="badge {cls}">{icons[freshness]} {labels[freshness]}</span>'


def _chart_style(fig, ax):
    """Apply consistent pastel styling to matplotlib charts."""
    fig.patch.set_facecolor("none")
    ax.set_facecolor("none")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#e5e7eb")
    ax.spines["bottom"].set_color("#e5e7eb")
    ax.tick_params(colors="#6b7280", labelsize=9)
    ax.xaxis.label.set_color("#6b7280")
    ax.yaxis.label.set_color("#6b7280")


PASTEL = ["#86efac","#93c5fd","#fca5a5","#fcd34d","#c4b5fd","#6ee7b7","#f9a8d4","#fdba74"]

# ─────────────────────────────────────────────
# AUTH PAGES
# ─────────────────────────────────────────────

def show_auth():
    col_center = st.columns([1, 2, 1])[1]
    with col_center:
        st.markdown("""
        <div class="auth-wrap fade-in">
            <div class="auth-logo">🥗 FreshGuard AI</div>
            <div class="auth-sub">Smart Food Expiry & Waste Manager</div>
        </div>
        """, unsafe_allow_html=True)

        tab_login, tab_signup = st.tabs(["🔑 Login", "✨ Sign Up"])

        with tab_login:
            with st.form("login_form"):
                st.subheader("Welcome back!")
                username = st.text_input("Username", placeholder="demo")
                password = st.text_input("Password", type="password", placeholder="••••••••")
                submitted = st.form_submit_button("Login →", use_container_width=True, type="primary")
            if submitted:
                user = login_user(username, password)
                if user:
                    st.session_state.logged_in = True
                    st.session_state.user      = user
                    seed_demo_data(user["id"])
                    st.success("Logged in! 🎉")
                    st.rerun()
                else:
                    st.error("Invalid credentials. Try demo / demo123")

            st.markdown("---")
            st.caption("🧪 **Demo account:** username `demo` · password `demo123`")
            # Ensure demo account exists
            create_user("demo", "demo123", "demo_family")

        with tab_signup:
            with st.form("signup_form"):
                st.subheader("Create your account")
                new_user   = st.text_input("Choose a username")
                new_pass   = st.text_input("Password", type="password")
                new_pass2  = st.text_input("Confirm Password", type="password")
                family_grp = st.text_input("Family Group (optional)", placeholder="e.g. Smith Family")
                submitted2 = st.form_submit_button("Create Account →", use_container_width=True)
            if submitted2:
                if not new_user or not new_pass:
                    st.warning("Please fill in all required fields.")
                elif new_pass != new_pass2:
                    st.error("Passwords do not match!")
                else:
                    ok, msg = create_user(new_user, new_pass, family_grp or None)
                    if ok:
                        st.success(msg + " Please log in.")
                    else:
                        st.error(msg)


# ─────────────────────────────────────────────
# SIDEBAR NAVIGATION
# ─────────────────────────────────────────────

NAV_ITEMS = [
    ("📊 Dashboard",          "Dashboard"),
    ("➕ Add Food",            "Add Food"),
    ("📦 Inventory",          "Inventory"),
    ("⚠️ Expiry Alerts",     "Expiry Alerts"),
    ("👨‍🍳 Recipe Suggestions", "Recipes"),
    ("📉 Waste Analytics",   "Analytics"),
    ("🛒 Smart Shopping",     "Shopping"),
    ("🌱 Sustainability",     "Sustainability"),
    ("👨‍👩‍👧 Family Mode",      "Family"),
]

def show_sidebar():
    user = st.session_state.user
    with st.sidebar:
        st.markdown(f"""
        <div style='text-align:center; padding:1rem 0 0.5rem'>
            <div style='font-family:"Playfair Display",serif; font-size:1.6rem; font-weight:700;
                        background:linear-gradient(135deg,#059669,#0284c7);
                        -webkit-background-clip:text; -webkit-text-fill-color:transparent;'>
                🥗 FreshGuard
            </div>
            <div style='font-size:0.75rem; color:#9ca3af; margin-top:2px;'>Smart Food Manager</div>
        </div>
        """, unsafe_allow_html=True)

        st.divider()

        # Show alerts count badge
        alerts = get_expiry_alerts(user["id"], warn_days=3)
        if alerts:
            st.markdown(f"""
            <div style='background:rgba(254,242,242,0.9); border:1px solid #fca5a5;
                        border-radius:10px; padding:8px 12px; font-size:0.82rem;
                        color:#991b1b; margin-bottom:0.8rem;'>
                🔔 <b>{len(alerts)}</b> item(s) expiring soon!
            </div>
            """, unsafe_allow_html=True)

        for label, key in NAV_ITEMS:
            active = "background:rgba(16,185,129,0.15); border-radius:10px;" if st.session_state.page == key else ""
            if st.sidebar.button(label, key=f"nav_{key}", use_container_width=True):
                st.session_state.page        = key
                st.session_state.recipe_open = None
                st.rerun()

        st.divider()

        # Daily tip
        tip = get_random_tip()
        st.markdown(f'<div class="tip-box">💡 <b>Tip:</b> {tip}</div>', unsafe_allow_html=True)

        st.markdown(f"""
        <div style='font-size:0.78rem; color:#9ca3af; text-align:center; padding-bottom:0.5rem;'>
            👤 {user["username"]}
            {"&nbsp;·&nbsp;🏠 " + user["family_group"] if user.get("family_group") else ""}
        </div>
        """, unsafe_allow_html=True)

        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user      = None
            st.rerun()


# ─────────────────────────────────────────────
# PAGE: DASHBOARD
# ─────────────────────────────────────────────

def page_dashboard():
    user    = st.session_state.user
    uid     = user["id"]
    items   = get_food_items(uid)
    alerts  = get_expiry_alerts(uid, warn_days=3)
    stats   = get_waste_stats(uid)
    score_d = calculate_sustainability_score(uid)
    summary = get_weekly_waste_summary(uid)

    st.markdown('<div class="page-title">📊 Dashboard</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-subtitle">Good day, <b>{user["username"]}</b>! Here\'s your food health overview.</div>', unsafe_allow_html=True)

    # Metric row
    urgent_count  = sum(1 for i in items if classify_freshness(i["days_remaining"]) == "urgent")
    warning_count = sum(1 for i in items if classify_freshness(i["days_remaining"]) == "warning")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{len(items)}</div>
            <div class="metric-label">Total Items</div>
        </div>""", unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value" style="background:linear-gradient(135deg,#ef4444,#b91c1c);-webkit-background-clip:text;">{urgent_count}</div>
            <div class="metric-label">🔴 Urgent</div>
        </div>""", unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value" style="background:linear-gradient(135deg,#f59e0b,#b45309);-webkit-background-clip:text;">{warning_count}</div>
            <div class="metric-label">🟡 Expiring Soon</div>
        </div>""", unsafe_allow_html=True)
    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{score_d['score']}</div>
            <div class="metric-label">🌱 Eco Score</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    col_l, col_r = st.columns([2, 1])

    with col_l:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 🔔 Items Needing Attention")
        if alerts:
            for item in alerts[:5]:
                f = classify_freshness(item["days_remaining"])
                days = item["days_remaining"]
                label = "Expired!" if days < 0 else (f"Expires today!" if days == 0 else f"Expires in {days} day(s)")
                icon  = "🔴" if f == "urgent" else "🟡"
                st.markdown(f"""
                <div class="alert-box {'warn' if f=='warning' else ''}">
                    {icon} <b>{item['food_name']}</b> — {label}
                    &nbsp;<span style='color:#9ca3af;font-size:0.8rem'>[{item['category']}]</span>
                </div>""", unsafe_allow_html=True)
        else:
            st.success("✅ All items are fresh! Great job.")
        st.markdown("</div>", unsafe_allow_html=True)

        # Weekly summary
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 📅 Weekly Summary")
        w = summary
        c1, c2 = st.columns(2)
        c1.metric("Items Consumed", w["consumed_count"], delta="this week")
        c2.metric("Items Wasted", w["wasted_count"],
                  delta=f"-{w['wasted_count']}" if w["wasted_count"] else None,
                  delta_color="inverse")
        if w["wasted_items"]:
            st.caption("Wasted: " + ", ".join(w["wasted_items"]))
        st.markdown("</div>", unsafe_allow_html=True)

    with col_r:
        # Eco score
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 🌱 Sustainability Score")
        score = score_d["score"]
        color = "#059669" if score >= 70 else ("#f59e0b" if score >= 40 else "#ef4444")
        st.markdown(f"""
        <div class="score-ring">
            <div class="score-big">{score}</div>
            <div style='font-size:0.8rem;color:#6b7280;'>out of 100</div>
        </div>
        <div class="score-bar-bg">
            <div class="score-bar-fill" style="width:{score}%;background:linear-gradient(90deg,{color},{color}aa);"></div>
        </div>
        <div style='text-align:center;font-size:0.85rem;color:{color};font-weight:600;margin-top:0.4rem;'>
            {score_d['label']}
        </div>
        <div style='font-size:0.78rem;color:#6b7280;text-align:center;margin-top:0.4rem;'>
            {score_d['message']}
        </div>
        """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        # Did you know
        st.markdown(f"""
        <div class="glass-card">
            <div style='font-weight:700;font-size:0.9rem;color:#059669;margin-bottom:0.4rem;'>💡 Did You Know?</div>
            <div style='font-size:0.83rem;color:#374151;'>{get_random_tip()}</div>
        </div>""", unsafe_allow_html=True)

        # Quick waste pie
        if stats["by_category"]:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown("#### 🗑️ Waste by Category")
            cats  = list(stats["by_category"].keys())
            vals  = list(stats["by_category"].values())
            fig, ax = plt.subplots(figsize=(3.5, 3.5))
            wedges, texts, autotexts = ax.pie(
                vals, labels=cats, autopct="%1.0f%%",
                colors=PASTEL[:len(cats)],
                startangle=90, pctdistance=0.78,
                wedgeprops={"edgecolor":"white","linewidth":2}
            )
            for t in texts: t.set_fontsize(8); t.set_color("#374151")
            for at in autotexts: at.set_fontsize(7); at.set_color("#374151")
            fig.patch.set_facecolor("none")
            ax.set_facecolor("none")
            st.pyplot(fig, use_container_width=True)
            plt.close()
            st.markdown("</div>", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# PAGE: ADD FOOD
# ─────────────────────────────────────────────

def page_add_food():
    user = st.session_state.user
    uid  = user["id"]

    st.markdown('<div class="page-title">➕ Add Food Item</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Scan a barcode or fill in the details manually.</div>', unsafe_allow_html=True)

    CATEGORIES = ["Dairy", "Vegetables", "Fruits", "Meat", "Packaged",
                  "Bakery", "Beverages", "Frozen", "Condiments", "Other"]
    STORAGES   = ["fridge", "room", "freezer"]
    UNITS      = ["item", "g", "kg", "litre", "ml", "bag", "box", "pack", "pieces"]

    col_form, col_tip = st.columns([2, 1])

    with col_form:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)

        # Barcode scan
        st.markdown("#### 📷 Barcode Scanner")
        barcode_input = st.text_input("Enter barcode number (EAN/UPC)", placeholder="e.g. 5901234123457")
        barcode_result = None

        if barcode_input:
            with st.spinner("Looking up barcode…"):
                barcode_result = lookup_barcode(barcode_input.strip())
            if barcode_result and barcode_result.get("name"):
                st.success(f"✅ Found: **{barcode_result['name']}**")
            else:
                st.warning("Product not found in OpenFoodFacts. Fill in manually.")

        st.divider()
        st.markdown("#### 🥦 Food Details")

        # Pre-fill from barcode
        prefill_name = barcode_result["name"] if barcode_result and barcode_result.get("name") else ""
        prefill_cat  = (barcode_result["category"].title()
                        if barcode_result and barcode_result.get("category")
                        else CATEGORIES[0])
        if prefill_cat not in CATEGORIES:
            prefill_cat = "Packaged"

        food_name  = st.text_input("Food Name *", value=prefill_name, placeholder="e.g. Organic Whole Milk")
        col_a, col_b = st.columns(2)
        with col_a:
            category     = st.selectbox("Category *", CATEGORIES, index=CATEGORIES.index(prefill_cat))
            storage_type = st.selectbox("Storage Type *", STORAGES)
        with col_b:
            quantity = st.number_input("Quantity", min_value=0.1, value=1.0, step=0.5)
            unit     = st.selectbox("Unit", UNITS)

        temperature = st.slider("Temperature (°C)", -25, 40,
                                {"fridge": 4, "room": 22, "freezer": -18}[storage_type])

        # ML prediction
        known = get_known_foods()
        food_for_ml = food_name if food_name in known else (
            next((k for k in known if k.lower() in food_name.lower()), "Rice")
            if food_name else "Rice"
        )
        predicted_days = predict_expiry(food_for_ml, storage_type, temperature)
        predicted_date = date.today() + timedelta(days=predicted_days)

        st.markdown(f"""
        <div style='background:rgba(209,250,229,0.8);border-radius:12px;padding:10px 14px;
                    margin:0.5rem 0;border:1px solid rgba(167,243,208,0.7);font-size:0.9rem;color:#065f46;'>
            🤖 <b>AI Prediction:</b> {food_for_ml} stored in {storage_type} at {temperature}°C
            → <b>{predicted_days} days</b> (until {predicted_date})
        </div>""", unsafe_allow_html=True)

        expiry_date = st.date_input("Expiry Date (override if needed)", value=predicted_date,
                                    min_value=date.today())

        image_file  = st.file_uploader("📸 Upload Image (optional)", type=["jpg","jpeg","png"])
        image_path  = None
        if image_file:
            os.makedirs("uploads", exist_ok=True)
            image_path = f"uploads/{image_file.name}"
            with open(image_path, "wb") as f:
                f.write(image_file.read())
            st.image(image_path, width=120)

        if st.button("✅ Add to Inventory", type="primary", use_container_width=True):
            if not food_name:
                st.error("Please enter a food name.")
            else:
                add_food_item(
                    uid, food_name, category, storage_type,
                    str(expiry_date), quantity, unit,
                    barcode_input or None, image_path
                )
                st.success(f"🎉 **{food_name}** added! Expires {expiry_date}.")
                st.balloons()

        st.markdown("</div>", unsafe_allow_html=True)

    with col_tip:
        st.markdown(f"""
        <div class="glass-card">
            <div style='font-weight:700;font-size:1rem;margin-bottom:1rem;color:#1f2937;'>🧠 AI Expiry Guide</div>
            <table style='width:100%;font-size:0.8rem;border-collapse:collapse;'>
                <tr style='background:rgba(209,250,229,0.5);'>
                    <th style='padding:6px;text-align:left;color:#065f46;'>Food</th>
                    <th style='padding:6px;text-align:center;color:#065f46;'>Fridge</th>
                    <th style='padding:6px;text-align:center;color:#065f46;'>Room</th>
                </tr>
                <tr><td style='padding:6px;'>Milk</td><td style='text-align:center;'>7d</td><td style='text-align:center;'>1d</td></tr>
                <tr style='background:rgba(243,244,246,0.4);'><td style='padding:6px;'>Chicken</td><td style='text-align:center;'>3d</td><td style='text-align:center;'>1d</td></tr>
                <tr><td style='padding:6px;'>Eggs</td><td style='text-align:center;'>21d</td><td style='text-align:center;'>7d</td></tr>
                <tr style='background:rgba(243,244,246,0.4);'><td style='padding:6px;'>Apples</td><td style='text-align:center;'>30d</td><td style='text-align:center;'>7d</td></tr>
                <tr><td style='padding:6px;'>Spinach</td><td style='text-align:center;'>5d</td><td style='text-align:center;'>2d</td></tr>
            </table>
        </div>
        <div class="glass-card" style='margin-top:1rem;'>
            <div style='font-weight:700;font-size:0.9rem;color:#1f2937;margin-bottom:0.5rem;'>📋 Quick Tips</div>
            <ul style='font-size:0.82rem;color:#374151;margin:0;padding-left:1.2rem;'>
                <li>Freezer items last 3–12× longer</li>
                <li>Lower temp = longer shelf life</li>
                <li>Seal containers to extend freshness</li>
                <li>First In, First Out — use older items first!</li>
            </ul>
        </div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# PAGE: INVENTORY
# ─────────────────────────────────────────────

def page_inventory():
    user  = st.session_state.user
    uid   = user["id"]
    items = get_food_items(uid)

    st.markdown('<div class="page-title">📦 Inventory</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-subtitle">{len(items)} active item(s) in your pantry</div>', unsafe_allow_html=True)

    if not items:
        st.info("Your inventory is empty. Add some food items to get started!")
        return

    # Filter & sort
    col_f, col_s = st.columns([2, 1])
    with col_f:
        search = st.text_input("🔍 Search", placeholder="Filter by name…")
    with col_s:
        sort_by = st.selectbox("Sort by", ["Expiry (soonest)", "Name", "Category"])

    cat_filter = st.multiselect(
        "Filter by category",
        options=sorted(set(i["category"] for i in items)),
        default=[]
    )

    filtered = [i for i in items
                if (not search or search.lower() in i["food_name"].lower())
                and (not cat_filter or i["category"] in cat_filter)]

    if sort_by == "Name":
        filtered.sort(key=lambda x: x["food_name"])
    elif sort_by == "Category":
        filtered.sort(key=lambda x: x["category"])
    # Default: already sorted by expiry from DB

    st.markdown(f"**{len(filtered)}** item(s) shown")

    for item in filtered:
        f    = classify_freshness(item["days_remaining"])
        days = item["days_remaining"]
        badge_html = _badge(f, days)

        with st.container():
            st.markdown(f"""
            <div class="food-card {f}">
                <div>
                    <div class="food-name">
                        {item['food_name']}
                        &nbsp;<span style='font-size:0.75rem;color:#9ca3af;font-weight:400;'>
                            {item['category']} · {item['storage_type']}
                        </span>
                    </div>
                    <div class="food-meta">
                        Qty: {item['quantity']} {item['unit']} &nbsp;·&nbsp;
                        Expires: {item['expiry_date']}
                    </div>
                </div>
                <div>{badge_html}</div>
            </div>""", unsafe_allow_html=True)

            col_u, col_w = st.columns([1, 1])
            with col_u:
                if st.button(f"✅ Used", key=f"used_{item['id']}"):
                    delete_item(item["id"], uid, was_wasted=False)
                    st.success(f"Marked '{item['food_name']}' as consumed!")
                    st.rerun()
            with col_w:
                if st.button(f"🗑️ Waste", key=f"waste_{item['id']}"):
                    delete_item(item["id"], uid, was_wasted=True)
                    st.warning(f"'{item['food_name']}' logged as waste.")
                    st.rerun()

        st.markdown("---")


# ─────────────────────────────────────────────
# PAGE: EXPIRY ALERTS
# ─────────────────────────────────────────────

def page_alerts():
    user   = st.session_state.user
    uid    = user["id"]

    st.markdown('<div class="page-title">⚠️ Expiry Alerts</div>', unsafe_allow_html=True)

    warn_days = st.slider("Alert window (days)", 1, 14, 3)
    alerts    = get_expiry_alerts(uid, warn_days)

    if not alerts:
        st.success(f"🎉 No items expiring within {warn_days} days. All fresh!")
        return

    st.markdown(f"**{len(alerts)}** item(s) expiring within **{warn_days} days**:")

    expired  = [i for i in alerts if i["days_remaining"] < 0]
    today_   = [i for i in alerts if i["days_remaining"] == 0]
    soon     = [i for i in alerts if 0 < i["days_remaining"] <= warn_days]

    if expired:
        st.markdown("#### 💀 Already Expired")
        for item in expired:
            st.markdown(f"""
            <div class="alert-box">
                ☠️ <b>{item['food_name']}</b> expired {abs(item['days_remaining'])} day(s) ago
                — Please discard immediately.
            </div>""", unsafe_allow_html=True)

    if today_:
        st.markdown("#### 🔴 Expiring Today!")
        for item in today_:
            st.markdown(f"""
            <div class="alert-box">
                🔴 <b>{item['food_name']}</b> — Use it today! Qty: {item['quantity']} {item['unit']}
            </div>""", unsafe_allow_html=True)

    if soon:
        st.markdown("#### 🟡 Expiring Soon")
        for item in soon:
            d = item["days_remaining"]
            st.markdown(f"""
            <div class="alert-box warn">
                🟡 <b>{item['food_name']}</b> expires in <b>{d} day(s)</b>
                ({item['expiry_date']}) — Qty: {item['quantity']} {item['unit']}
            </div>""", unsafe_allow_html=True)

    # Smart reminder
    foods_str = ", ".join(i["food_name"] for i in alerts[:3])
    st.markdown(f"""
    <div class="glass-card" style='margin-top:1rem;'>
        <div style='font-weight:700;color:#1f2937;margin-bottom:0.4rem;'>📋 Smart Reminder</div>
        <div style='font-size:0.88rem;color:#374151;'>
            Consider cooking with <b>{foods_str}</b> today.
            Check the Recipe Suggestions page for ideas!
        </div>
    </div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# PAGE: RECIPES
# ─────────────────────────────────────────────

def page_recipes():
    user  = st.session_state.user
    uid   = user["id"]
    items = get_food_items(uid)

    st.markdown('<div class="page-title">👨‍🍳 Recipe Suggestions</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Recipes tailored to your expiring ingredients.</div>', unsafe_allow_html=True)

    expiring = [i for i in items if i["days_remaining"] <= 5]
    if not expiring:
        expiring = items[:5]

    recipes = get_recipe_suggestions(expiring)

    if st.session_state.recipe_open:
        recipe = st.session_state.recipe_open
        if st.button("← Back to recipes"):
            st.session_state.recipe_open = None
            st.rerun()

        st.markdown(f"""
        <div class="glass-card fade-in">
            <div style='font-family:"Playfair Display",serif;font-size:1.8rem;font-weight:700;color:#1f2937;'>
                {recipe['emoji']} {recipe['name']}
            </div>
            <div style='font-size:0.85rem;color:#059669;margin:0.4rem 0 1rem;'>
                Uses: {recipe.get('uses', ', '.join(recipe['ingredients'][:2]))}
            </div>
            <div style='font-weight:700;color:#374151;margin-bottom:0.5rem;'>📋 Ingredients</div>
            <ul style='color:#374151;font-size:0.9rem;'>
        """, unsafe_allow_html=True)

        for ing in recipe["ingredients"]:
            st.markdown(f"<li>{ing}</li>", unsafe_allow_html=True)

        st.markdown("""</ul><div style='font-weight:700;color:#374151;margin:1rem 0 0.5rem;'>
        👨‍🍳 How to Cook</div><ol style='color:#374151;font-size:0.9rem;line-height:1.8;'>""",
        unsafe_allow_html=True)

        for step in recipe["steps"]:
            st.markdown(f"<li>{step}</li>", unsafe_allow_html=True)

        st.markdown("</ol></div>", unsafe_allow_html=True)
        return

    if not recipes:
        st.info("Add food items to get personalised recipe suggestions!")
        return

    cols = st.columns(2)
    for i, recipe in enumerate(recipes):
        with cols[i % 2]:
            st.markdown(f"""
            <div class="recipe-card">
                <div style='font-size:2rem;'>{recipe['emoji']}</div>
                <div class="recipe-title">{recipe['name']}</div>
                <div class="recipe-uses">Uses: {recipe.get('uses','Mixed ingredients')}</div>
                <div style='font-size:0.78rem;color:#9ca3af;margin-top:4px;'>
                    {len(recipe['ingredients'])} ingredients · {len(recipe['steps'])} steps
                </div>
            </div>""", unsafe_allow_html=True)
            if st.button(f"🍽️ View Recipe", key=f"recipe_{i}"):
                st.session_state.recipe_open = recipe
                st.rerun()


# ─────────────────────────────────────────────
# PAGE: WASTE ANALYTICS
# ─────────────────────────────────────────────

def page_analytics():
    user  = st.session_state.user
    uid   = user["id"]
    stats = get_waste_stats(uid)
    items = get_food_items(uid)

    st.markdown('<div class="page-title">📉 Waste Analytics</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Understand your food consumption & waste patterns.</div>', unsafe_allow_html=True)

    # Summary cards
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""<div class="metric-card">
            <div class="metric-value">{stats['total_items']}</div>
            <div class="metric-label">Total Logged</div></div>""", unsafe_allow_html=True)
    with col2:
        st.markdown(f"""<div class="metric-card">
            <div class="metric-value" style="background:linear-gradient(135deg,#10b981,#059669);-webkit-background-clip:text;">
                {stats['consumed_items']}</div>
            <div class="metric-label">✅ Consumed</div></div>""", unsafe_allow_html=True)
    with col3:
        st.markdown(f"""<div class="metric-card">
            <div class="metric-value" style="background:linear-gradient(135deg,#ef4444,#b91c1c);-webkit-background-clip:text;">
                {stats['wasted_items']}</div>
            <div class="metric-label">🗑️ Wasted</div></div>""", unsafe_allow_html=True)
    with col4:
        st.markdown(f"""<div class="metric-card">
            <div class="metric-value" style="background:linear-gradient(135deg,#f59e0b,#b45309);-webkit-background-clip:text;">
                {stats['waste_pct']}%</div>
            <div class="metric-label">Waste Rate</div></div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    col_l, col_r = st.columns(2)

    # Bar chart — waste by category
    with col_l:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 🗑️ Waste by Category")
        if stats["by_category"]:
            cats = list(stats["by_category"].keys())
            vals = list(stats["by_category"].values())
            fig, ax = plt.subplots(figsize=(5, 3.5))
            bars = ax.barh(cats, vals, color=PASTEL[:len(cats)], edgecolor="white", linewidth=1.5)
            ax.set_xlabel("Items Wasted")
            ax.bar_label(bars, padding=4, fontsize=9, color="#374151")
            _chart_style(fig, ax)
            st.pyplot(fig, use_container_width=True)
            plt.close()
        else:
            st.info("No waste logged yet. Great job! 🎉")
        st.markdown("</div>", unsafe_allow_html=True)

    # Pie chart — current inventory distribution
    with col_r:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 📦 Inventory by Category")
        if items:
            cat_counts: dict = {}
            for item in items:
                cat_counts[item["category"]] = cat_counts.get(item["category"], 0) + 1
            fig, ax = plt.subplots(figsize=(4.5, 3.5))
            wedges, texts, autotexts = ax.pie(
                list(cat_counts.values()),
                labels=list(cat_counts.keys()),
                autopct="%1.0f%%",
                colors=PASTEL[:len(cat_counts)],
                startangle=90,
                wedgeprops={"edgecolor":"white","linewidth":2}
            )
            for t in texts: t.set_fontsize(8); t.set_color("#374151")
            for at in autotexts: at.set_fontsize(7); at.set_color("#374151")
            fig.patch.set_facecolor("none")
            ax.set_facecolor("none")
            st.pyplot(fig, use_container_width=True)
            plt.close()
        else:
            st.info("Add items to see inventory distribution.")
        st.markdown("</div>", unsafe_allow_html=True)

    # Consumption patterns bar
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("#### 📊 Consumption Patterns (Consumed vs Wasted)")
    consumed_cats: dict = {}
    wasted_cats  : dict = {}
    from utils import connect_db
    conn = connect_db()
    rows = conn.execute("SELECT category, was_wasted, COUNT(*) as n FROM waste_log WHERE user_id=? GROUP BY category, was_wasted", (uid,)).fetchall()
    conn.close()
    for r in rows:
        if r["was_wasted"]:
            wasted_cats[r["category"]]   = r["n"]
        else:
            consumed_cats[r["category"]] = r["n"]

    all_cats = sorted(set(list(consumed_cats.keys()) + list(wasted_cats.keys())))
    if all_cats:
        x  = np.arange(len(all_cats))
        w  = 0.38
        fig, ax = plt.subplots(figsize=(8, 3.5))
        b1 = ax.bar(x - w/2, [consumed_cats.get(c,0) for c in all_cats],
                    width=w, label="Consumed", color="#86efac", edgecolor="white")
        b2 = ax.bar(x + w/2, [wasted_cats.get(c,0) for c in all_cats],
                    width=w, label="Wasted",   color="#fca5a5", edgecolor="white")
        ax.set_xticks(x); ax.set_xticklabels(all_cats, rotation=30, ha="right")
        ax.legend(fontsize=9)
        ax.bar_label(b1, padding=3, fontsize=8, color="#065f46")
        ax.bar_label(b2, padding=3, fontsize=8, color="#b91c1c")
        _chart_style(fig, ax)
        st.pyplot(fig, use_container_width=True)
        plt.close()
    else:
        st.info("Mark items as consumed or wasted to see patterns.")
    st.markdown("</div>", unsafe_allow_html=True)

    # Most wasted callout
    if stats["most_wasted"] != "—":
        st.markdown(f"""
        <div style='background:rgba(254,242,242,0.9);border-radius:14px;padding:1rem 1.2rem;
                    border:1px solid #fca5a5;border-left:4px solid #ef4444;'>
            ⚠️ <b>Most Wasted Item:</b> {stats['most_wasted']}
            &nbsp;— Consider buying less or using it sooner!
        </div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# PAGE: SMART SHOPPING
# ─────────────────────────────────────────────

def page_shopping():
    user = st.session_state.user
    uid  = user["id"]

    st.markdown('<div class="page-title">🛒 Smart Shopping Suggestions</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">AI-powered suggestions based on your habits.</div>', unsafe_allow_html=True)

    suggestions = get_smart_shopping_suggestions(uid)
    wasted      = {w["food_name"] for w in get_frequently_wasted(uid)}
    consumed    = get_frequently_consumed(uid, 5)

    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("#### 🛍️ Recommended Items to Buy")
    st.markdown("Items you frequently use and are less likely to waste:")
    tags = "".join(f'<span class="shop-tag">🛒 {s}</span>' for s in suggestions)
    st.markdown(f'<div style="margin-top:0.6rem;">{tags}</div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    col_l, col_r = st.columns(2)
    with col_l:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### ✅ Your Frequently Used Items")
        if consumed:
            for item in consumed:
                st.markdown(f"""
                <div style='display:flex;justify-content:space-between;padding:6px 0;
                            border-bottom:1px solid rgba(229,231,235,0.5);font-size:0.88rem;'>
                    <span>🥄 <b>{item['food_name']}</b></span>
                    <span style='color:#059669;font-weight:600;'>{item['use_count']}× used</span>
                </div>""", unsafe_allow_html=True)
        else:
            st.caption("Mark items as consumed to see patterns.")
        st.markdown("</div>", unsafe_allow_html=True)

    with col_r:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### ⚠️ Frequently Wasted — Buy Less!")
        fw = get_frequently_wasted(uid)
        if fw:
            for item in fw:
                st.markdown(f"""
                <div style='display:flex;justify-content:space-between;padding:6px 0;
                            border-bottom:1px solid rgba(229,231,235,0.5);font-size:0.88rem;'>
                    <span>🗑️ <b>{item['food_name']}</b></span>
                    <span style='color:#ef4444;font-weight:600;'>{item['waste_count']}× wasted</span>
                </div>""", unsafe_allow_html=True)
        else:
            st.success("No frequently wasted items! 🎉")
        st.markdown("</div>", unsafe_allow_html=True)

    # Export shopping list
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("#### 📋 Generate Shopping List")
    extra_items = st.text_area("Add any extra items (one per line):", height=80)
    if st.button("📄 Generate List", type="primary"):
        extra = [e.strip() for e in extra_items.splitlines() if e.strip()]
        all_items = suggestions + extra
        list_text = "\n".join(f"☐  {item}" for item in all_items)
        st.text_area("Your Shopping List (copy this!):", value=list_text, height=200)
    st.markdown("</div>", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# PAGE: SUSTAINABILITY
# ─────────────────────────────────────────────

def page_sustainability():
    user  = st.session_state.user
    uid   = user["id"]
    score = calculate_sustainability_score(uid)
    stats = get_waste_stats(uid)

    st.markdown('<div class="page-title">🌱 Sustainability Score</div>', unsafe_allow_html=True)

    col_score, col_info = st.columns([1, 2])

    with col_score:
        st.markdown('<div class="glass-card" style="text-align:center;">', unsafe_allow_html=True)
        s = score["score"]
        color = "#059669" if s >= 70 else ("#f59e0b" if s >= 40 else "#ef4444")
        st.markdown(f"""
        <div style='font-family:"Playfair Display",serif;font-size:4rem;font-weight:700;
                    background:linear-gradient(135deg,{color},{color}99);
                    -webkit-background-clip:text;-webkit-text-fill-color:transparent;'>
            {s}
        </div>
        <div style='font-size:0.85rem;color:#6b7280;'>/ 100</div>
        <div class="score-bar-bg" style='margin:0.8rem 0;'>
            <div class="score-bar-fill" style="width:{s}%;background:linear-gradient(90deg,{color},{color}99);"></div>
        </div>
        <div style='font-weight:700;color:{color};font-size:1rem;'>{score['label']}</div>
        <div style='font-size:0.82rem;color:#6b7280;margin-top:0.5rem;'>{score['message']}</div>
        <div style='margin-top:1rem;background:rgba(209,250,229,0.6);border-radius:10px;padding:10px;'>
            <div style='font-size:1.4rem;font-weight:700;color:#059669;'>{score['kg_saved']} kg</div>
            <div style='font-size:0.78rem;color:#065f46;'>food saved 🎉</div>
        </div>""", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with col_info:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 🏆 Sustainability Levels")
        levels = [
            ("🏆 Eco Champion",    "90–100", "#059669"),
            ("🌿 Green Guardian",  "75–89",  "#10b981"),
            ("🌱 Mindful Consumer","55–74",  "#34d399"),
            ("📚 Learning Mode",   "35–54",  "#fbbf24"),
            ("⚠️ Needs Attention", "0–34",   "#ef4444"),
        ]
        for label, rng, c in levels:
            active = "font-weight:700;" if label.split()[1] in score["label"] else "opacity:0.6;"
            st.markdown(f"""
            <div style='display:flex;align-items:center;gap:10px;margin-bottom:8px;{active}'>
                <div style='width:12px;height:12px;border-radius:50%;background:{c};flex-shrink:0;'></div>
                <span style='font-size:0.88rem;color:#1f2937;'>{label}</span>
                <span style='font-size:0.78rem;color:#9ca3af;margin-left:auto;'>{rng} pts</span>
            </div>""", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 🎯 Daily Goal")
        goal = min(100, s + 5)
        st.markdown(f"""
        <div style='font-size:0.9rem;color:#374151;margin-bottom:0.6rem;'>
            Your next target: <b style='color:#059669;'>{goal} points</b>
        </div>
        <div class="score-bar-bg">
            <div class="score-bar-fill" style="width:{s}%;"></div>
        </div>
        <ul style='font-size:0.83rem;color:#374151;margin-top:0.8rem;'>
            <li>Use items before they expire</li>
            <li>Mark consumed items promptly</li>
            <li>Buy only what you'll use</li>
            <li>Store food correctly (fridge vs room)</li>
        </ul>""", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # Global impact box
    total_users_est = 1000
    global_kg = round(score["kg_saved"] * total_users_est / 1000, 1)
    st.markdown(f"""
    <div class="glass-card" style='background:linear-gradient(135deg,rgba(209,250,229,0.9),rgba(224,242,254,0.9));'>
        <div style='font-weight:700;font-size:1rem;color:#065f46;margin-bottom:0.5rem;'>🌍 Global Impact (Estimated)</div>
        <div style='font-size:0.88rem;color:#374151;'>
            If all FreshGuard users achieved your score, together we could save
            <b style='color:#059669;'>~{global_kg} tonnes</b> of food per year — reducing CO₂ emissions and feeding more people!
        </div>
    </div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# PAGE: FAMILY MODE
# ─────────────────────────────────────────────

def page_family():
    user = st.session_state.user
    uid  = user["id"]
    fgrp = user.get("family_group")

    st.markdown('<div class="page-title">👨‍👩‍👧 Family Mode</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Share inventory and track food across your household.</div>', unsafe_allow_html=True)

    if not fgrp:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### Join or Create a Family Group")
        new_group = st.text_input("Enter a family group name", placeholder="e.g. Smith Family")
        if st.button("Join / Create Group", type="primary"):
            if new_group:
                from utils import connect_db
                conn = connect_db()
                conn.execute("UPDATE users SET family_group=? WHERE id=?", (new_group, uid))
                conn.commit()
                conn.close()
                st.session_state.user["family_group"] = new_group
                st.success(f"Joined group: **{new_group}**! Share this name with family members.")
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)
        return

    from utils import get_family_members
    members = get_family_members(fgrp)

    st.markdown(f"""
    <div class="glass-card">
        <div style='font-weight:700;font-size:1rem;color:#1f2937;margin-bottom:0.6rem;'>
            🏠 Family Group: <span style='color:#059669;'>{fgrp}</span>
        </div>
        <div style='font-size:0.88rem;color:#374151;'>
            {len(members)} member(s) in this group:
            {", ".join(f"<b>{m['username']}</b>" for m in members)}
        </div>
    </div>""", unsafe_allow_html=True)

    # Shared inventory
    shared_items = get_food_items(uid, include_family=True, family_group=fgrp)
    st.markdown(f"#### 📦 Shared Inventory ({len(shared_items)} items)")

    if shared_items:
        member_map = {m["id"]: m["username"] for m in members}
        for item in shared_items[:20]:
            f    = classify_freshness(item["days_remaining"])
            badge = _badge(f, item["days_remaining"])
            owner = member_map.get(item["user_id"], "Member")
            st.markdown(f"""
            <div class="food-card {f}">
                <div>
                    <div class="food-name">{item['food_name']}
                        <span style='font-size:0.72rem;color:#9ca3af;'> · {item['category']}</span>
                    </div>
                    <div class="food-meta">Added by <b>{owner}</b> · Qty: {item['quantity']} {item['unit']}</div>
                </div>
                {badge}
            </div>""", unsafe_allow_html=True)
    else:
        st.info("No shared items yet. Family members can add items from their accounts.")

    st.markdown(f"""
    <div class="glass-card" style='margin-top:1rem;'>
        <div style='font-weight:700;color:#1f2937;margin-bottom:0.4rem;'>💡 Family Tips</div>
        <ul style='font-size:0.85rem;color:#374151;'>
            <li>Share the group name <b>"{fgrp}"</b> with household members when they sign up.</li>
            <li>Each member manages their own items — everyone can see the full household inventory.</li>
            <li>Coordinate cooking to use expiring items efficiently!</li>
        </ul>
    </div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# MAIN APP ROUTER
# ─────────────────────────────────────────────

# Ensure model is trained on startup
if not os.path.exists("freshguard_model.pkl"):
    train_model()

if not st.session_state.logged_in:
    show_auth()
else:
    show_sidebar()
    page = st.session_state.page

    if   page == "Dashboard":   page_dashboard()
    elif page == "Add Food":    page_add_food()
    elif page == "Inventory":   page_inventory()
    elif page == "Expiry Alerts": page_alerts()
    elif page == "Recipes":     page_recipes()
    elif page == "Analytics":   page_analytics()
    elif page == "Shopping":    page_shopping()
    elif page == "Sustainability": page_sustainability()
    elif page == "Family":      page_family()
