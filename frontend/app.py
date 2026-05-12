import os
from collections import defaultdict
from pathlib import Path
import re

import requests
import streamlit as st


st.set_page_config(page_title="ClosetMind", page_icon="🤖", layout="wide")

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
NAV_ITEMS = ["Home", "Wardrobe", "Outfit Planner", "History", "Suggestions", "Color Palette", "Designer Space"]
WARDROBE_ORDER = [
    "shirt",
    "tshirts",
    "hoodies",
    "jacket",
    "pants",
    "jeans",
    "skirts",
    "dress",
    "saree",
    "lehenga",
    "kurta",
    "sherwani",
    "dupatta",
    "ethnic jacket",
    "indo-western",
    "contemporary ethnic",
    "street fusion",
    "shoes",
    "accessory",
]
WARDROBE_LABELS = {
    "shirt": "Shirts and Tops",
    "tshirts": "T-Shirts",
    "hoodies": "Hoodies",
    "pants": "Bottoms",
    "jeans": "Jeans",
    "skirts": "Skirts",
    "dress": "Dresses",
    "jacket": "Outerwear",
    "saree": "Sarees",
    "lehenga": "Lehengas",
    "kurta": "Kurtas",
    "sherwani": "Sherwanis",
    "dupatta": "Dupattas",
    "ethnic jacket": "Ethnic Jackets",
    "indo-western": "Indo-Western",
    "contemporary ethnic": "Contemporary Ethnic",
    "street fusion": "Street Fusion",
    "shoes": "Footwear",
    "accessory": "Accessories",
}


def inject_styles():
    st.markdown(
        """
        <style>
        :root {
            --cm-bg: #fff7f7;
            --cm-board: #ffffff;
            --cm-board-2: #fffdfd;
            --cm-mauve: #e60023;
            --cm-blush: #fff0f2;
            --cm-lilac: #ffe2e6;
            --cm-ink: #222222;
            --cm-soft: #6b6b6b;
            --cm-border: rgba(230, 0, 35, 0.10);
        }
        .stApp {
            background: linear-gradient(180deg, #fff7f7 0%, #fffefe 100%);
            color: var(--cm-ink);
        }
        .block-container {
            max-width: 98vw;
            width: 98vw;
            margin-top: 0.35rem;
            margin-bottom: 0.75rem;
            background: linear-gradient(180deg, var(--cm-board) 0%, var(--cm-board-2) 100%);
            border-radius: 28px;
            padding: 0.9rem 1.1rem 1.2rem 1.1rem;
            box-shadow: 0 18px 45px rgba(230, 0, 35, 0.08);
        }
        [data-testid="stSidebar"] {display:none;}
        .block-container {
            padding-top: 0.8rem;
        }
        .cm-nav {
            position: sticky;
            top: 0.25rem;
            z-index: 50;
            backdrop-filter: blur(18px);
            background: rgba(255,255,255,0.84);
            border: 1px solid rgba(255,255,255,0.45);
            border-radius: 22px;
            padding: 0.85rem 1rem;
            margin-bottom: 1rem;
            box-shadow: 0 16px 34px rgba(230, 0, 35, 0.08);
        }
        .cm-nav-brand {
            font-size: 1.15rem;
            font-weight: 700;
            letter-spacing: 0.02em;
            color: var(--cm-ink);
        }
        .cm-nav-sub {
            color: var(--cm-soft);
            font-size: 0.76rem;
            text-transform: uppercase;
            letter-spacing: 0.16em;
        }
        .cm-topbar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 1rem;
            margin-bottom: 1rem;
        }
        .cm-topbar-left .eyebrow {
            color: var(--cm-soft);
            font-size: 0.74rem;
            letter-spacing: 0.14em;
            text-transform: uppercase;
        }
        .cm-topbar-left .headline {
            color: var(--cm-ink);
            font-size: 1.7rem;
            font-weight: 700;
            margin-top: 0.18rem;
        }
        .cm-mini {
            background: rgba(173, 143, 168, 0.14);
            border-radius: 16px;
            padding: 0.78rem 0.9rem;
            border: 1px solid rgba(144, 121, 145, 0.16);
            min-width: 140px;
        }
        .cm-mini strong {
            display: block;
            color: var(--cm-soft);
            font-size: 0.77rem;
            margin-bottom: 0.28rem;
        }
        .cm-mini span {
            color: var(--cm-ink);
            font-weight: 650;
        }
        .cm-hero {
            padding: 1.1rem 1.2rem;
            border-radius: 22px;
            background: linear-gradient(135deg, rgba(255,241,243,0.96), rgba(255,255,255,0.96));
            border: 1px solid rgba(255,255,255,0.6);
            color: var(--cm-ink);
            box-shadow: 0 14px 32px rgba(230, 0, 35, 0.08);
            margin-bottom: 0.95rem;
        }
        .cm-hero h1 {
            margin: 0 0 0.35rem 0;
            font-size: 1.95rem;
            letter-spacing: -0.03em;
        }
        .cm-hero p {
            margin: 0;
            color: var(--cm-soft);
            font-size: 0.95rem;
            max-width: 820px;
        }
        .cm-panel, .cm-profile-card {
            background: rgba(255,255,255,0.4);
            border: 1px solid var(--cm-border);
            border-radius: 20px;
            padding: 0.95rem;
            box-shadow: 0 12px 24px rgba(230,0,35,0.06);
            margin-bottom: 0.9rem;
        }
        .cm-metric {
            background: rgba(255,255,255,0.42);
            border-radius: 18px;
            padding: 0.95rem 1rem;
            border: 1px solid var(--cm-border);
            box-shadow: 0 10px 18px rgba(145,122,145,0.08);
        }
        .cm-card-title {
            font-weight: 650;
            margin-top: 0.45rem;
            color: var(--cm-ink);
        }
        .cm-tag {
            display: inline-block;
            background: rgba(255,255,255,0.72);
            color: var(--cm-ink);
            border-radius: 999px;
            padding: 0.22rem 0.64rem;
            margin: 0.1rem 0.25rem 0.1rem 0;
            font-size: 0.78rem;
            border: 1px solid rgba(145,122,145,0.14);
        }
        .cm-swatch {
            display: inline-block;
            width: 22px;
            height: 22px;
            border-radius: 999px;
            margin-right: 8px;
            border: 1px solid rgba(0,0,0,0.1);
            vertical-align: middle;
        }
        .cm-guidance {
            background: linear-gradient(135deg, rgba(222,239,231,0.7), rgba(232,224,245,0.62));
            border-radius: 18px;
            padding: 0.9rem 1rem;
            border: 1px solid rgba(145,122,145,0.12);
            color: var(--cm-ink);
        }
        .cm-auth-shell {
            position: relative;
            overflow: hidden;
            border-radius: 34px;
            padding: 1.3rem 1.4rem 1.6rem 1.4rem;
            background: linear-gradient(135deg, #d91535 0%, #ff4b63 100%);
            min-height: 82vh;
            box-shadow: 0 26px 70px rgba(230, 0, 35, 0.20);
        }
        .cm-auth-shell::before {
            content: "";
            position: absolute;
            width: 520px;
            height: 520px;
            border-radius: 999px;
            background: rgba(255,255,255,0.12);
            top: -160px;
            left: -120px;
        }
        .cm-auth-shell::after {
            content: "";
            position: absolute;
            width: 560px;
            height: 560px;
            border-radius: 999px;
            background: rgba(255,255,255,0.08);
            bottom: -240px;
            right: -120px;
        }
        .cm-auth-nav {
            position: relative;
            z-index: 2;
            display: flex;
            justify-content: space-between;
            align-items: center;
            color: white;
            margin-bottom: 2rem;
        }
        .cm-auth-brand {
            font-size: 2rem;
            font-weight: 800;
            letter-spacing: -0.04em;
        }
        .cm-auth-tagline {
            margin-top: 0.18rem;
            font-size: 0.95rem;
            opacity: 0.92;
            letter-spacing: 0.06em;
            text-transform: uppercase;
        }
        .cm-auth-links {
            display: flex;
            gap: 1.1rem;
            font-weight: 600;
            font-size: 0.95rem;
            flex-wrap: wrap;
        }
        .cm-auth-links span {
            opacity: 0.95;
        }
        .cm-auth-hero {
            position: relative;
            z-index: 2;
            color: white;
            padding: 2.6rem 0.4rem 1rem 0.4rem;
        }
        .cm-auth-hero h1 {
            font-size: 4.2rem;
            line-height: 0.95;
            margin: 0 0 1rem 0;
            letter-spacing: -0.05em;
            max-width: 560px;
        }
        .cm-auth-hero p {
            max-width: 560px;
            font-size: 1.02rem;
            line-height: 1.8;
            opacity: 0.92;
        }
        .cm-auth-pill {
            display: inline-block;
            margin-top: 1.15rem;
            padding: 0.82rem 1.3rem;
            background: rgba(255,255,255,0.18);
            border: 1px solid rgba(255,255,255,0.35);
            color: white;
            border-radius: 999px;
            font-weight: 700;
        }
        .cm-auth-card {
            position: relative;
            z-index: 2;
            margin-top: 1.2rem;
            background: white;
            border-radius: 30px;
            padding: 1.45rem 1.2rem 1.35rem 1.2rem;
            box-shadow: 0 24px 50px rgba(63, 16, 22, 0.24);
            width: min(100%, 430px);
            margin-left: auto;
            margin-right: 0;
        }
        .cm-auth-card h3 {
            color: #2a2a2a;
            text-align: center;
            margin-bottom: 0.2rem;
        }
        .cm-auth-card p {
            color: #7a7a7a;
            text-align: center;
            margin-bottom: 0.8rem;
        }
        .cm-profile-avatar-wrap {
            text-align: center;
            margin-bottom: 0.85rem;
        }
        .cm-profile-avatar {
            width: 148px;
            height: 148px;
            object-fit: cover;
            border-radius: 999px;
            border: 6px solid rgba(230, 0, 35, 0.10);
            box-shadow: 0 18px 35px rgba(230, 0, 35, 0.12);
            margin: 0 auto 0.8rem auto;
            display: block;
        }
        .cm-profile-name {
            font-size: 1.15rem;
            font-weight: 700;
            color: var(--cm-ink);
            margin-bottom: 0.2rem;
        }
        .cm-profile-sub {
            color: var(--cm-soft);
            font-size: 0.9rem;
            margin-bottom: 0.7rem;
        }
        .cm-info-chip {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            background: rgba(255, 240, 242, 0.96);
            color: var(--cm-ink);
            border: 1px solid rgba(230, 0, 35, 0.08);
            border-radius: 999px;
            padding: 0.35rem 0.72rem;
            margin: 0.14rem;
            font-size: 0.8rem;
        }
        .stButton > button, .stDownloadButton > button, [data-testid="baseButton-secondary"] {
            border-radius: 999px;
            border: 1px solid rgba(230,0,35,0.14);
            background: linear-gradient(135deg, #e60023 0%, #ff385c 100%);
            color: #fffaf8;
            font-weight: 600;
            padding: 0.52rem 1rem;
            box-shadow: 0 8px 18px rgba(230,0,35,0.16);
        }
        .stButton > button:hover, .stDownloadButton > button:hover, [data-testid="baseButton-secondary"]:hover {
            border-color: rgba(118,97,120,0.26);
            color: #fffaf8;
        }
        div[data-baseweb="select"] > div, .stTextInput > div > div, .stTextArea textarea, .stNumberInput div[data-baseweb="input"] > div {
            border-radius: 16px !important;
            border-color: rgba(144,121,145,0.14) !important;
            background: rgba(255,255,255,0.78) !important;
        }
        .stTabs [data-baseweb="tab-list"] { gap: 0.45rem; }
        .stTabs [data-baseweb="tab"] {
            background: rgba(255,255,255,0.62);
            border-radius: 999px;
            padding: 0.45rem 0.9rem;
            border: 1px solid rgba(144,121,145,0.14);
        }
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, #fff1f3 0%, #ffe2e6 100%);
        }
        .cm-chat-bubble {
            background: rgba(255,255,255,0.48);
            border: 1px solid var(--cm-border);
            border-radius: 18px;
            padding: 0.95rem 1rem;
            margin-bottom: 0.8rem;
            box-shadow: 0 10px 18px rgba(145,122,145,0.08);
        }
        .cm-chat-user {
            background: linear-gradient(135deg, rgba(243,219,229,0.9), rgba(232,224,245,0.85));
        }
        .cm-chat-role {
            color: var(--cm-soft);
            font-size: 0.74rem;
            text-transform: uppercase;
            letter-spacing: 0.12em;
            margin-bottom: 0.32rem;
        }
        div[data-testid="stPopover"] {
            position: fixed;
            right: 1.6rem;
            bottom: 1.4rem;
            z-index: 9999;
        }
        div[data-testid="stPopover"] button {
            width: 62px;
            height: 62px;
            border-radius: 999px !important;
            background: linear-gradient(135deg, #e60023 0%, #ff385c 100%) !important;
            color: #fffaf8 !important;
            border: none !important;
            box-shadow: 0 14px 30px rgba(230, 0, 35, 0.28) !important;
            font-size: 1.45rem !important;
        }
        .cm-chat-hint {
            color: var(--cm-soft);
            font-size: 0.82rem;
            margin-bottom: 0.55rem;
        }
        div[data-testid="stForm"] {
            background: rgba(255,255,255,0.34);
            border-radius: 18px;
            padding: 0.35rem;
        }
        [data-testid="stFileUploader"] {
            background: rgba(255,255,255,0.55);
            border-radius: 18px;
            padding: 0.45rem 0.55rem;
            border: 1px dashed rgba(144,121,145,0.18);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_state():
    st.session_state.setdefault("token", None)
    st.session_state.setdefault("user", None)
    st.session_state.setdefault("wardrobe_items", [])
    st.session_state.setdefault("outfit_result", None)
    st.session_state.setdefault("outfit_history", [])
    st.session_state.setdefault("style_shop", [])
    st.session_state.setdefault("nav", "Home")
    st.session_state.setdefault("selected_history_label", "")
    st.session_state.setdefault("pending_upload", None)
    st.session_state.setdefault("profile", None)
    st.session_state.setdefault("assistant_messages", [])
    st.session_state.setdefault("assistant_main_result", None)
    st.session_state.setdefault("assistant_city", "Delhi")
    st.session_state.setdefault("designer_dashboard", None)


def display_name() -> str:
    profile = st.session_state.get("profile") or {}
    return profile.get("full_name") or st.session_state.get("user", {}).get("email", "Stylist")


def auth_headers():
    token = st.session_state.get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def signup(email: str, password: str):
    response = requests.post(
        f"{BACKEND_URL}/auth/signup",
        json={
            "email": email,
            "password": password,
            "role": st.session_state.get("signup_role", "user"),
            "style_preferences": st.session_state.get("signup_style_preferences", ""),
        },
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    st.session_state["token"] = payload["access_token"]
    st.session_state["user"] = payload["user"]


def login(email: str, password: str):
    response = requests.post(
        f"{BACKEND_URL}/auth/login",
        data={"username": email, "password": password},
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    st.session_state["token"] = payload["access_token"]
    st.session_state["user"] = payload["user"]


def fetch_wardrobe():
    response = requests.get(f"{BACKEND_URL}/wardrobe", headers=auth_headers(), timeout=20)
    response.raise_for_status()
    st.session_state["wardrobe_items"] = response.json()


def fetch_history():
    response = requests.get(f"{BACKEND_URL}/outfits/history", headers=auth_headers(), timeout=20)
    response.raise_for_status()
    st.session_state["outfit_history"] = response.json()


def fetch_style_shop():
    response = requests.get(f"{BACKEND_URL}/outfits/style-shop", headers=auth_headers(), timeout=20)
    response.raise_for_status()
    st.session_state["style_shop"] = response.json()


def fetch_profile():
    response = requests.get(f"{BACKEND_URL}/profile", headers=auth_headers(), timeout=20)
    response.raise_for_status()
    st.session_state["profile"] = response.json()


def fetch_designer_dashboard():
    response = requests.get(f"{BACKEND_URL}/designer/dashboard", headers=auth_headers(), timeout=30)
    response.raise_for_status()
    st.session_state["designer_dashboard"] = response.json()


def refresh_data():
    fetch_wardrobe()
    fetch_history()
    fetch_style_shop()
    fetch_profile()
    user = st.session_state.get("user") or {}
    if user.get("role") == "designer":
        try:
            fetch_designer_dashboard()
        except requests.HTTPError:
            st.session_state["designer_dashboard"] = None


def analyze_item(image_file):
    files = {"image": (image_file.name, image_file.getvalue(), image_file.type)}
    response = requests.post(
        f"{BACKEND_URL}/wardrobe/analyze",
        headers=auth_headers(),
        files=files,
        timeout=90,
    )
    response.raise_for_status()
    st.session_state["pending_upload"] = response.json()
    return response.json()


def confirm_item(
    temp_token: str,
    item_type: str,
    color: str,
    style: str,
    label: str,
    category_group: str = "western",
    season: str = "all-season",
    fabric: str = "unknown",
    tags: list[str] | None = None,
    is_favorite: bool = False,
):
    response = requests.post(
        f"{BACKEND_URL}/wardrobe/confirm",
        headers=auth_headers(),
        json={
            "temp_token": temp_token,
            "type": item_type,
            "color": color,
            "style": style,
            "label": label,
            "category_group": category_group,
            "season": season,
            "fabric": fabric,
            "tags": tags or [],
            "is_favorite": is_favorite,
        },
        timeout=30,
    )
    response.raise_for_status()
    fetch_wardrobe()
    fetch_style_shop()
    st.session_state["pending_upload"] = None
    return response.json()


def delete_item(item_id: int):
    response = requests.delete(f"{BACKEND_URL}/wardrobe/{item_id}", headers=auth_headers(), timeout=20)
    response.raise_for_status()
    fetch_wardrobe()
    fetch_style_shop()


def update_item(
    item_id: int,
    item_type: str,
    color: str,
    style: str,
    label: str,
    category_group: str = "western",
    season: str = "all-season",
    fabric: str = "unknown",
    tags: list[str] | None = None,
    is_favorite: bool = False,
):
    response = requests.put(
        f"{BACKEND_URL}/wardrobe/{item_id}",
        headers=auth_headers(),
        json={
            "type": item_type,
            "color": color,
            "style": style,
            "label": label,
            "category_group": category_group,
            "season": season,
            "fabric": fabric,
            "tags": tags or [],
            "is_favorite": is_favorite,
        },
        timeout=20,
    )
    response.raise_for_status()
    fetch_wardrobe()
    fetch_style_shop()


def save_profile(full_name: str, phone_number: str, gender_identity: str, style_identity: str, bio: str, photo_file):
    data = {
        "full_name": full_name,
        "phone_number": phone_number,
        "gender_identity": gender_identity,
        "style_identity": style_identity,
        "bio": bio,
    }
    files = {"photo": (photo_file.name, photo_file.getvalue(), photo_file.type)} if photo_file else None
    response = requests.post(f"{BACKEND_URL}/profile", headers=auth_headers(), data=data, files=files, timeout=90)
    response.raise_for_status()
    st.session_state["profile"] = response.json()
    return response.json()


def generate_outfit(
    occasion: str,
    style_preference: str,
    city: str,
    mood: str,
    budget: str,
    fit_preference: str,
    dress_code: str,
    clothing_mode: str,
    color_preference: str,
):
    response = requests.post(
        f"{BACKEND_URL}/outfits/generate",
        headers=auth_headers(),
        json={
            "occasion": occasion,
            "style_preference": style_preference,
            "city": city,
            "country_code": "IN",
            "mood": mood,
            "budget": budget,
            "fit_preference": fit_preference,
            "dress_code": dress_code,
            "clothing_mode": clothing_mode,
            "color_preference": color_preference,
        },
        timeout=60,
    )
    response.raise_for_status()
    st.session_state["outfit_result"] = response.json()


def ask_assistant(message: str, city: str):
    response = requests.post(
        f"{BACKEND_URL}/assistant/query",
        headers=auth_headers(),
        json={"message": message, "city": city, "country_code": "IN"},
        timeout=90,
    )
    response.raise_for_status()
    return response.json()


def ask_assistant_to_shop(query: str, budget_note: str = "under Rs 2500"):
    response = requests.post(
        f"{BACKEND_URL}/assistant/shop",
        headers=auth_headers(),
        json={"query": query, "budget_note": budget_note},
        timeout=90,
    )
    response.raise_for_status()
    return response.json()


def mark_outfit_as_worn():
    result = st.session_state.get("outfit_result")
    if not result:
        return

    visual = result.get("outfit_visual", {})
    payload = {
        "occasion": st.session_state.get("current_occasion", "Daily Wear"),
        "style_preference": st.session_state.get("current_style_preference", "Casual"),
        "top_item_id": (visual.get("top") or {}).get("item_id"),
        "bottom_item_id": (visual.get("bottom") or {}).get("item_id"),
        "shoes_item_id": (visual.get("shoes") or {}).get("item_id"),
        "accessory_item_ids": [item["item_id"] for item in visual.get("accessories", []) if item],
    }
    response = requests.post(f"{BACKEND_URL}/outfits/wear", headers=auth_headers(), json=payload, timeout=20)
    response.raise_for_status()
    fetch_history()
    st.success("Saved as today's outfit. Future plans will try to rotate away from it.")


def add_designer_client(client_email: str):
    response = requests.post(
        f"{BACKEND_URL}/designer/clients",
        headers=auth_headers(),
        json={"client_email": client_email},
        timeout=30,
    )
    response.raise_for_status()
    fetch_designer_dashboard()


def create_designer_recommendation(user_id: int, title: str, notes: str, moodboard: list[str], schedule_for: str):
    response = requests.post(
        f"{BACKEND_URL}/designer/recommendations",
        headers=auth_headers(),
        json={
            "user_id": user_id,
            "title": title,
            "notes": notes,
            "moodboard": moodboard,
            "schedule_for": schedule_for,
        },
        timeout=30,
    )
    response.raise_for_status()
    fetch_designer_dashboard()


def render_topbar():
    profile = st.session_state.get("profile") or {}
    name = display_name()
    season = profile.get("season", "Palette pending")
    st.markdown(
        f"""
        <div class="cm-topbar">
            <div class="cm-topbar-left">
                <div class="eyebrow">ClosetMind Dashboard</div>
                <div class="headline">Hello, {name}!</div>
            </div>
            <div style="display:flex; gap:0.75rem; align-items:center;">
                <div class="cm-mini"><strong>Color Season</strong><span>{season}</span></div>
                <div class="cm-mini"><strong>Items Saved</strong><span>{len(st.session_state.get('wardrobe_items', []))}</span></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_home():
    render_hero(
        "AI Fashion-Tech Workspace",
        "Plan premium looks, manage your smart wardrobe, and collaborate with a stylist workflow built on multi-agent reasoning.",
    )
    render_overview_metrics()
    user = st.session_state.get("user") or {}
    profile = st.session_state.get("profile") or {}
    left, right = st.columns([1.4, 1])
    with left:
        open_panel()
        st.markdown("### Your AI fashion workflow")
        for step in [
            "1. Upload wardrobe pieces across western, traditional, or fusion styles.",
            "2. Analyze your profile image for palette and undertone recommendations.",
            "3. Generate context-aware outfits with planner, gap detection, and shopping agents.",
            "4. Save wear history and refine your fashion memory over time.",
        ]:
            st.write(step)
        close_panel()
    with right:
        open_panel()
        st.markdown("### Account snapshot")
        st.write(f"Role: {user.get('role', 'user').title()}")
        st.write(f"Style preferences: {user.get('style_preferences') or profile.get('style_identity', 'Not set')}")
        st.write(f"Palette season: {profile.get('season', 'Pending analysis')}")
        st.write(f"Validation status: {profile.get('validation_status', 'pending').replace('_', ' ').title()}")
        close_panel()

    history = st.session_state.get("outfit_history", [])
    if history:
        st.markdown("### Recent Style Timeline")
        timeline_cols = st.columns(min(3, len(history[:3])))
        for index, entry in enumerate(history[:3]):
            with timeline_cols[index]:
                open_panel()
                st.markdown(f"**{entry['occasion']}**")
                st.caption(f"{entry['worn_on']} • {entry['style_preference']}")
                close_panel()


def render_designer_space():
    user = st.session_state.get("user") or {}
    if user.get("role") != "designer":
        render_hero("Designer Space", "Role-based designer workflows are available only for fashion designers.")
        open_panel()
        st.warning("Your account is currently a user/model account. Create a designer account to manage clients and curated recommendations.")
        close_panel()
        return

    if st.session_state.get("designer_dashboard") is None:
        try:
            fetch_designer_dashboard()
        except requests.HTTPError as exc:
            st.error(f"Could not load designer dashboard: {exc.response.text}")
            return

    dashboard = st.session_state.get("designer_dashboard") or {}
    render_hero("Designer Space", "Manage client wardrobes, curate looks, and schedule recommendations in one luxury workflow.")
    metric_cols = st.columns(3)
    metrics = [
        ("Clients", str(dashboard.get("total_clients", 0))),
        ("Recommendations", str(dashboard.get("total_recommendations", 0))),
        ("Scheduled", str(dashboard.get("pending_schedules", 0))),
    ]
    for col, (label, value) in zip(metric_cols, metrics):
        with col:
            st.markdown(f'<div class="cm-metric"><strong>{label}</strong><br><span style="font-size:1.55rem;">{value}</span></div>', unsafe_allow_html=True)

    left, right = st.columns([1, 1.3])
    with left:
        open_panel()
        st.markdown("### Add client")
        with st.form("designer_client_form"):
            client_email = st.text_input("Client email")
            submit = st.form_submit_button("Add client")
            if submit and client_email.strip():
                try:
                    add_designer_client(client_email.strip())
                    st.success("Client linked successfully.")
                    st.rerun()
                except requests.HTTPError as exc:
                    st.error(f"Could not add client: {exc.response.text}")
        close_panel()

        open_panel()
        st.markdown("### Client roster")
        clients = dashboard.get("clients", [])
        if not clients:
            st.info("No clients linked yet.")
        for client in clients[:8]:
            st.markdown(f"**{client['client_name'] or client['client_email']}**")
            st.caption(f"{client['client_email']} • {client['wardrobe_count']} wardrobe items • {client['style_identity'].title()}")
        close_panel()

    with right:
        open_panel()
        st.markdown("### Create curated recommendation")
        clients = dashboard.get("clients", [])
        if not clients:
            st.info("Add a client first to create recommendations.")
        else:
            client_map = {f"{item['client_name'] or item['client_email']} ({item['client_email']})": item for item in clients}
            with st.form("designer_recommendation_form"):
                client_label = st.selectbox("Client", list(client_map.keys()))
                title = st.text_input("Recommendation title", value="Capsule look suggestion")
                notes = st.text_area("Stylist notes", placeholder="Explain silhouette, color pairing, layering, and accessories.")
                moodboard = st.text_input("Moodboard keywords", placeholder="muted beige, saree drape, sharp tailoring")
                schedule_for = st.text_input("Schedule for", placeholder="2026-05-20 evening event")
                submit = st.form_submit_button("Publish recommendation")
                if submit:
                    try:
                        create_designer_recommendation(
                            client_map[client_label]["client_user_id"],
                            title,
                            notes,
                            [item.strip() for item in moodboard.split(",") if item.strip()],
                            schedule_for,
                        )
                        st.success("Recommendation published.")
                        st.rerun()
                    except requests.HTTPError as exc:
                        st.error(f"Could not create recommendation: {exc.response.text}")

        st.markdown("### Recommendation history")
        recommendations = dashboard.get("recommendations", [])
        if not recommendations:
            st.caption("No recommendations yet.")
        for recommendation in recommendations[:6]:
            st.markdown(f"**{recommendation['title']}**")
            st.caption(f"Client #{recommendation['user_id']} • {recommendation['created_at'][:10]} • {recommendation.get('schedule_for') or 'unscheduled'}")
            st.write(recommendation["notes"])
        close_panel()


def render_auth():
    st.markdown(
        """
        <div class="cm-auth-shell">
            <div class="cm-auth-nav">
                <div>
                    <div class="cm-auth-brand">ClosetMind</div>
                    <div class="cm-auth-tagline">Think less, dress better</div>
                </div>
                <div class="cm-auth-links">
                    <span>Home</span>
                    <span>Features</span>
                    <span>Looks</span>
                    <span>Contact</span>
                </div>
            </div>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.45, 0.95], gap="large")
    with left:
        st.markdown(
            """
            <div class="cm-auth-hero">
                <h1>Creative<br>fashion intelligence.</h1>
                <p>
                    ClosetMind is your AI-powered wardrobe assistant for faster styling, better outfit planning,
                    premium closet management, and smarter fashion decisions powered by multi-agent reasoning.
                </p>
                <div class="cm-auth-pill">Explore your signature style</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        st.markdown(
            """
            <div class="cm-auth-card">
                <h3>Welcome back</h3>
                <p>Access your wardrobe, palette, and curated looks.</p>
            """,
            unsafe_allow_html=True,
        )
        tab_login, tab_signup = st.tabs(["Login", "Sign Up"])

        with tab_login:
            with st.form("login_form"):
                email = st.text_input("Email", key="login_email")
                password = st.text_input("Password", type="password", key="login_password")
                submitted = st.form_submit_button("Login")
                if submitted:
                    try:
                        login(email, password)
                        refresh_data()
                        st.success("Logged in successfully")
                        st.rerun()
                    except requests.HTTPError as exc:
                        st.error(f"Login failed: {exc.response.text}")

        with tab_signup:
            with st.form("signup_form"):
                email = st.text_input("Email", key="signup_email")
                password = st.text_input("Password", type="password", key="signup_password")
                st.selectbox("Account role", ["user", "designer"], key="signup_role")
                st.text_input("Style preferences", key="signup_style_preferences", placeholder="Minimal neutrals, traditional festive, soft fusion...")
                submitted = st.form_submit_button("Create Account")
                if submitted:
                    try:
                        signup(email, password)
                        refresh_data()
                        st.success("Account created successfully")
                        st.rerun()
                    except requests.HTTPError as exc:
                        st.error(f"Signup failed: {exc.response.text}")
        st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)


def render_tag_row(tag_text: str):
    tags = [tag.strip().title() for tag in str(tag_text).split(",") if tag.strip()]
    if not tags:
        return
    html = "".join(f'<span class="cm-tag">{tag}</span>' for tag in tags)
    st.markdown(html, unsafe_allow_html=True)


def render_color_chips(colors: list[str], label: str):
    st.markdown(f"**{label}**")
    if not colors:
        st.caption("Not analyzed yet.")
        return
    swatch_html = "".join(
        f'<span class="cm-tag"><span class="cm-swatch" style="background:{color};"></span>{color.title()}</span>'
        for color in colors
    )
    st.markdown(swatch_html, unsafe_allow_html=True)


def render_image_card(item: dict | None, title: str):
    st.markdown(f"**{title}**")
    if not item:
        st.info("Not available")
        return
    path = Path(item["image_path"])
    if path.exists():
        st.image(str(path), use_column_width=True)
    st.markdown(f'<div class="cm-card-title">{item["label"]}</div>', unsafe_allow_html=True)
    st.caption(f"{item['color'].title()} | {item['type'].title()}")
    render_tag_row(item["style"])


def render_hero(title: str, description: str):
    st.markdown(
        f"""
        <div class="cm-hero">
            <h1>{title}</h1>
            <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def open_panel():
    st.markdown('<div class="cm-panel">', unsafe_allow_html=True)


def close_panel():
    st.markdown("</div>", unsafe_allow_html=True)


def render_overview_metrics():
    items = st.session_state.get("wardrobe_items", [])
    history = st.session_state.get("outfit_history", [])
    style_shop = st.session_state.get("style_shop", [])
    unique_types = len({item["type"] for item in items})
    col1, col2, col3, col4 = st.columns(4)
    metrics = [
        ("Wardrobe Items", str(len(items))),
        ("Categories", str(unique_types)),
        ("Looks Saved", str(len(history))),
        ("Buy Ideas", str(len(style_shop))),
    ]
    for col, metric in zip((col1, col2, col3, col4), metrics):
        with col:
            st.markdown(
                f'<div class="cm-metric"><strong>{metric[0]}</strong><br><span style="font-size:1.55rem;">{metric[1]}</span></div>',
                unsafe_allow_html=True,
            )


def render_system_overview():
    st.markdown("### Agentic System Overview")
    col1, col2 = st.columns([1, 1])
    with col1:
        open_panel()
        st.markdown("**Core stack**")
        render_tag_row("FastAPI, Streamlit, SQLite, Google Gemini")
        st.markdown("**Agents**")
        render_tag_row("Outfit Planner, Gap Detection, Shopping Suggestion, Assistant Router")
        close_panel()
    with col2:
        open_panel()
        st.markdown("**Tools and memory**")
        render_tag_row("Weather API, SerpAPI, Wardrobe Memory, Wear History, Profile Palette")
        st.caption("ClosetMind combines multi-agent reasoning, persistent memory, and tool use for planning and shopping support.")
        close_panel()


def render_top_navigation():
    user = st.session_state["user"]
    current_nav = st.session_state.get("nav", "Home")
    if current_nav not in NAV_ITEMS:
        current_nav = "Home"
        st.session_state["nav"] = current_nav

    st.markdown(
        f"""
        <div class="cm-nav">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap;">
                <div>
                    <div class="cm-nav-brand">ClosetMind</div>
                    <div class="cm-nav-sub">Think less, dress better</div>
                </div>
                <div style="display:flex;align-items:center;gap:0.6rem;flex-wrap:wrap;">
                    <span class="cm-tag">Role: {user.get('role', 'user').title()}</span>
                    <span class="cm-tag">Notifications</span>
                    <span class="cm-tag">{display_name()}</span>
                    <span class="cm-tag">Profile</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    nav_cols = st.columns([1, 1, 1, 1, 1, 1, 1, 0.85, 0.85, 0.85])
    for index, item in enumerate(NAV_ITEMS):
        with nav_cols[index]:
            if st.button(item, key=f"nav_{item}", use_container_width=True):
                st.session_state["nav"] = item
                st.rerun()
    with nav_cols[7]:
        if st.button("Refresh", use_container_width=True):
            refresh_data()
            st.rerun()
    with nav_cols[8]:
        if st.button("Logout", use_container_width=True):
            st.session_state["token"] = None
            st.session_state["user"] = None
            st.session_state["wardrobe_items"] = []
            st.session_state["outfit_result"] = None
            st.session_state["outfit_history"] = []
            st.session_state["style_shop"] = []
            st.session_state["profile"] = None
            st.session_state["assistant_messages"] = []
            st.session_state["assistant_main_result"] = None
            st.session_state["designer_dashboard"] = None
            st.rerun()
    with nav_cols[9]:
        if st.button("Profile", use_container_width=True):
            st.session_state["nav"] = "Color Palette"
            st.rerun()



def render_upload_panel():
    open_panel()
    st.subheader("Luxury Wardrobe Intake")
    st.caption("Upload one garment image, validate it, review AI predictions, and enrich it with fashion metadata before it enters memory.")
    with st.form("upload_form"):
        image_file = st.file_uploader("Upload clothing image", type=["png", "jpg", "jpeg"])
        submitted = st.form_submit_button("Analyze Image")
        if submitted and image_file:
            try:
                predicted = analyze_item(image_file)
                st.success(f"AI detected: {predicted['label']} | {predicted['style']}")
            except requests.HTTPError as exc:
                st.error(f"Upload failed: {exc.response.text}")

    pending = st.session_state.get("pending_upload")
    if pending:
        st.markdown("### Review Before Saving")
        preview_col, edit_col = st.columns([1, 1])
        with preview_col:
            image_path = Path(pending["image_path"])
            if image_path.exists():
                st.image(str(image_path), use_column_width=True)
        with edit_col:
            with st.form("confirm_upload_form"):
                item_type = st.selectbox(
                    "Type",
                    ["shirt", "pants", "dress", "jacket", "shoes", "accessory"],
                    index=["shirt", "pants", "dress", "jacket", "shoes", "accessory"].index(pending["type"]),
                )
                color = st.text_input("Color", value=pending["color"])
                style = st.text_input("Style tags", value=pending["style"])
                label = st.text_input("Label", value=pending["label"])
                category_group = st.selectbox("Style family", ["western", "traditional", "fusion"], index=["western", "traditional", "fusion"].index(pending.get("category_group", "western")))
                season = st.selectbox("Season", ["all-season", "summer", "winter", "festive", "monsoon"])
                fabric = st.text_input("Fabric", value=pending.get("fabric", "unknown"))
                tags = st.text_input("Tags", value=", ".join(pending.get("tags", [])))
                is_favorite = st.checkbox("Mark as favorite")
                save = st.form_submit_button("Save to Wardrobe")
                if save:
                    try:
                        created = confirm_item(
                            pending["temp_token"],
                            item_type,
                            color,
                            style,
                            label,
                            category_group,
                            season,
                            fabric,
                            [item.strip() for item in tags.split(",") if item.strip()],
                            is_favorite,
                        )
                        st.success(f"Saved as {created['label']}")
                        st.rerun()
                    except requests.HTTPError as exc:
                        st.error(f"Could not save item: {exc.response.text}")
    close_panel()


def render_profile():
    render_hero("Color Palette Studio", "Upload a clean portrait to unlock luxury palette analysis, validation, celebrity inspiration, and premium styling direction.")
    profile = st.session_state.get("profile") or {}

    left, right = st.columns([1, 1])
    with left:
        st.markdown('<div class="cm-profile-card">', unsafe_allow_html=True)
        st.subheader("Profile Completion")
        with st.form("profile_form"):
            full_name = st.text_input("Full name", value=profile.get("full_name", ""))
            phone_number = st.text_input("Phone number", value=profile.get("phone_number", ""))
            st.text_input("Email", value=profile.get("email", st.session_state.get("user", {}).get("email", "")), disabled=True)
            gender_identity = st.selectbox(
                "Shopping preference",
                ["women", "men", "unisex"],
                index=["women", "men", "unisex"].index(profile.get("gender_identity", "women"))
                if profile.get("gender_identity", "women") in ["women", "men", "unisex"]
                else 0,
            )
            style_identity = st.selectbox(
                "Style identity",
                ["casual", "minimal", "formal", "streetwear", "party", "traditional"],
                index=["casual", "minimal", "formal", "streetwear", "party", "traditional"].index(profile.get("style_identity", "casual"))
                if profile.get("style_identity", "casual") in ["casual", "minimal", "formal", "streetwear", "party", "traditional"]
                else 0,
            )
            bio = st.text_area("Style note", value=profile.get("bio", ""), placeholder="Example: prefers clean lines, muted tones, and elegant basics.")
            photo_file = st.file_uploader("Upload a clear face photo", type=["png", "jpg", "jpeg"], key="profile_photo")
            submitted = st.form_submit_button("Save Profile and Analyze Colors")
            if submitted:
                try:
                    saved = save_profile(full_name, phone_number, gender_identity, style_identity, bio, photo_file)
                    st.success(f"Profile updated for {saved.get('full_name') or 'your account'}.")
                    st.rerun()
                except requests.HTTPError as exc:
                    st.error(f"Profile update failed: {exc.response.text}")
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown('<div class="cm-profile-card">', unsafe_allow_html=True)
        st.subheader("Color Analysis")
        photo_path = profile.get("photo_path", "")
        if photo_path and Path(photo_path).exists():
            full_name = profile.get("full_name") or display_name()
            st.markdown('<div class="cm-profile-avatar-wrap">', unsafe_allow_html=True)
            left_gap, photo_col, right_gap = st.columns([1.2, 1, 1.2])
            with photo_col:
                st.image(photo_path, width=148)
            st.markdown(f'<div class="cm-profile-name">{full_name}</div>', unsafe_allow_html=True)
            st.markdown(
                f'<div class="cm-profile-sub">{profile.get("email", st.session_state.get("user", {}).get("email", ""))}</div>',
                unsafe_allow_html=True,
            )
            if profile.get("phone_number"):
                st.markdown(f'<span class="cm-info-chip">{profile.get("phone_number")}</span>', unsafe_allow_html=True)
            st.markdown(
                f'<span class="cm-info-chip">{profile.get("gender_identity", "women").title()}</span>'
                f'<span class="cm-info-chip">{profile.get("style_identity", "casual").title()}</span>',
                unsafe_allow_html=True,
            )
            st.markdown("</div>", unsafe_allow_html=True)
        facts1, facts2, facts3 = st.columns(3)
        facts1.metric("Undertone", profile.get("undertone", "neutral").title())
        facts2.metric("Season", profile.get("season", "Soft Autumn"))
        facts3.metric("Contrast", profile.get("contrast_level", "medium").title())
        st.caption(f"Shopping preference: {profile.get('gender_identity', 'women').title()}")
        st.caption(f"Validation: {profile.get('validation_status', 'pending').replace('_', ' ').title()}")
        render_color_chips(profile.get("best_colors", []), "Best colors for you")
        render_color_chips(profile.get("recommended_neutrals", []), "Best neutrals")
        render_color_chips(profile.get("accent_colors", []), "Best accent shades")
        render_color_chips(profile.get("avoid_colors", []), "Use less")
        render_color_chips(profile.get("metals", []), "Flattering metals")
        if profile.get("celebrity_inspiration"):
            st.markdown("**Celebrity inspiration**")
            render_tag_row(", ".join(profile.get("celebrity_inspiration", [])))
        st.markdown(
            f'<div class="cm-guidance"><strong>Stylist note</strong><br>{profile.get("style_guidance", "Upload a portrait to generate personal color guidance.")}</div>',
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)


def group_wardrobe(items: list[dict]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        grouped[item["type"]].append(item)
    return grouped


def render_wardrobe_group(items: list[dict], group_key: str):
    if not items:
        st.info(f"No items in {WARDROBE_LABELS[group_key].lower()} yet.")
        return

    columns = st.columns(3)
    for index, item in enumerate(items):
        with columns[index % 3]:
            open_panel()
            path = Path(item["image_path"])
            if path.exists():
                st.image(str(path), use_column_width=True)
            st.markdown(f'<div class="cm-card-title">{item["label"]}</div>', unsafe_allow_html=True)
            st.caption(f"{item['color'].title()} | {item['type'].title()} | {item.get('category_group', 'western').title()} | {item.get('season', 'all-season').title()}")
            render_tag_row(item["style"])
            if item.get("tags"):
                render_tag_row(", ".join(item.get("tags", [])))
            with st.expander("Edit classification"):
                with st.form(f"edit_{item['item_id']}"):
                    item_type = st.selectbox(
                        "Type",
                        ["shirt", "pants", "dress", "jacket", "shoes", "accessory"],
                        index=["shirt", "pants", "dress", "jacket", "shoes", "accessory"].index(item["type"]),
                        key=f"type_{item['item_id']}",
                    )
                    color = st.text_input("Color", value=item["color"], key=f"color_{item['item_id']}")
                    style = st.text_input("Style tags", value=item["style"], key=f"style_{item['item_id']}")
                    label = st.text_input("Label", value=item["label"], key=f"label_{item['item_id']}")
                    category_group = st.selectbox("Style family", ["western", "traditional", "fusion"], index=["western", "traditional", "fusion"].index(item.get("category_group", "western")), key=f"group_{item['item_id']}")
                    season = st.selectbox("Season", ["all-season", "summer", "winter", "festive", "monsoon"], index=["all-season", "summer", "winter", "festive", "monsoon"].index(item.get("season", "all-season")) if item.get("season", "all-season") in ["all-season", "summer", "winter", "festive", "monsoon"] else 0, key=f"season_{item['item_id']}")
                    fabric = st.text_input("Fabric", value=item.get("fabric", "unknown"), key=f"fabric_{item['item_id']}")
                    tags = st.text_input("Tags", value=", ".join(item.get("tags", [])), key=f"tags_{item['item_id']}")
                    is_favorite = st.checkbox("Favorite", value=item.get("is_favorite", False), key=f"fav_{item['item_id']}")
                    submitted = st.form_submit_button("Save changes")
                    if submitted:
                        try:
                            update_item(
                                item["item_id"],
                                item_type,
                                color,
                                style,
                                label,
                                category_group,
                                season,
                                fabric,
                                [value.strip() for value in tags.split(",") if value.strip()],
                                is_favorite,
                            )
                            st.success("Updated")
                            st.rerun()
                        except requests.HTTPError as exc:
                            st.error(f"Update failed: {exc.response.text}")
            if st.button("Delete", key=f"delete_{group_key}_{item['item_id']}"):
                delete_item(item["item_id"])
                st.rerun()
            close_panel()


def render_wardrobe():
    render_hero("Wardrobe", "A premium wardrobe console with fashion families, seasonal metadata, and review-before-save classification.")
    render_overview_metrics()
    render_upload_panel()

    items = st.session_state.get("wardrobe_items", [])
    if not items:
        st.info("No wardrobe items yet. Upload a few clothes to build your smart closet.")
        return

    filter_cols = st.columns(4)
    selected_family = filter_cols[0].selectbox("Fashion family", ["all", "western", "traditional", "fusion"])
    selected_color = filter_cols[1].text_input("Color filter", placeholder="beige, navy, olive")
    selected_season = filter_cols[2].selectbox("Season", ["all", "all-season", "summer", "winter", "festive", "monsoon"])
    selected_style = filter_cols[3].text_input("Style tag", placeholder="formal, party, minimal")

    filtered_items = []
    for item in items:
        if selected_family != "all" and item.get("category_group") != selected_family:
            continue
        if selected_color and selected_color.lower() not in item.get("color", "").lower():
            continue
        if selected_season != "all" and item.get("season") != selected_season:
            continue
        if selected_style and selected_style.lower() not in item.get("style", "").lower():
            continue
        filtered_items.append(item)

    grouped = group_wardrobe(filtered_items)
    visible_keys = [key for key in WARDROBE_ORDER if key in grouped or key in WARDROBE_LABELS]
    tabs = st.tabs([WARDROBE_LABELS[key] for key in visible_keys])
    for tab, key in zip(tabs, visible_keys):
        with tab:
            render_wardrobe_group(grouped.get(key, []), key)


def render_planner():
    render_hero("Outfit Planner", "Generate premium fashion cards with mood, dress code, palette context, and western-traditional-fusion reasoning.")
    render_overview_metrics()
    profile = st.session_state.get("profile") or {}
    if profile.get("best_colors"):
        st.caption(
            "Palette active: "
            + ", ".join(color.title() for color in profile.get("best_colors", [])[:3])
            + f" | Season: {profile.get('season', 'Soft Autumn')}"
        )

    planner_presets = {
        "western": {
            "occasions": ["College", "Office", "Party", "Travel", "Date Night", "Brunch", "Airport Look"],
            "styles": ["Casual", "Formal", "Minimal", "Streetwear", "Party", "Smart Chic"],
            "dress_codes": ["smart casual", "business", "cocktail", "street luxe", "semi formal"],
            "moods": ["confident", "playful", "elegant", "bold", "soft"],
            "fits": ["regular", "relaxed", "tailored", "oversized"],
        },
        "traditional": {
            "occasions": ["Wedding", "Festival", "Puja", "Reception", "Engagement", "Haldi", "Mehendi", "Family Function"],
            "styles": ["Elegant", "Festive", "Regal", "Classic", "Traditional", "Graceful"],
            "dress_codes": ["festive", "ceremonial", "ethnic formal", "wedding glam", "traditional classic"],
            "moods": ["royal", "graceful", "festive", "soft", "statement"],
            "fits": ["structured", "flowy", "tailored", "comfortable"],
        },
        "fusion": {
            "occasions": ["Sangeet", "Cocktail Night", "Festive Brunch", "Wedding Guest", "College Fest", "Influencer Event", "Dinner Party"],
            "styles": ["Fusion", "Contemporary Ethnic", "Statement", "Minimal Glam", "Indo-Western", "Chic"],
            "dress_codes": ["fusion festive", "elevated casual", "cocktail", "fashion forward", "modern ethnic"],
            "moods": ["bold", "playful", "fashion-forward", "confident", "experimental"],
            "fits": ["regular", "draped", "tailored", "flowy"],
        },
        "all": {
            "occasions": ["College", "Office", "Party", "Travel", "Wedding", "Festival", "Puja", "Date Night", "Sangeet", "Family Function"],
            "styles": ["Casual", "Formal", "Minimal", "Streetwear", "Festive", "Traditional", "Fusion", "Elegant"],
            "dress_codes": ["smart casual", "business", "festive", "cocktail", "ethnic formal", "fashion forward"],
            "moods": ["confident", "playful", "elegant", "bold", "soft", "festive"],
            "fits": ["regular", "relaxed", "tailored", "oversized", "flowy"],
        },
    }

    open_panel()
    top_row = st.columns([1.05, 1, 1.05])
    clothing_mode = top_row[0].selectbox("Fashion family", ["western", "traditional", "fusion", "all"])
    preset = planner_presets[clothing_mode]
    city = top_row[1].text_input("City", value="Delhi")
    color_preference = top_row[2].text_input(
        "Color preference",
        placeholder="wedding red, ivory gold, beige, emerald",
    )

    st.caption(
        {
            "western": "Use this for office, college, party, and everyday western styling.",
            "traditional": "Use this for weddings, festivals, puja looks, and ethnic celebrations.",
            "fusion": "Use this for sangeet, wedding guest dressing, festive brunch, and Indo-western looks.",
            "all": "Use this when you want the planner to mix western, traditional, and fusion wardrobe items.",
        }[clothing_mode]
    )

    col1, col2, col3 = st.columns(3)
    occasion = col1.selectbox("Occasion", preset["occasions"])
    style_preference = col2.selectbox("Style Preference", preset["styles"])
    dress_code = col3.selectbox("Dress code", preset["dress_codes"])

    extra1, extra2, extra3, extra4 = st.columns(4)
    mood = extra1.selectbox("Mood", preset["moods"])
    budget = extra2.selectbox("Budget", ["flexible", "under 2500", "under 5000", "under 10000", "luxury"])
    fit_preference = extra3.selectbox("Fit preference", preset["fits"])
    weather_hint = extra4.selectbox("Weather feel", ["auto from city", "hot", "humid", "rainy", "cold", "pleasant"])

    if weather_hint != "auto from city":
        st.caption(f"Planner note: city weather will still be checked, but your manual preference '{weather_hint}' can guide the styling tone during demo.")
    st.session_state["current_occasion"] = occasion
    st.session_state["current_style_preference"] = style_preference

    if st.button("Run Multi-Agent Planner"):
        try:
            generate_outfit(occasion, style_preference, city, mood, budget, fit_preference, dress_code, clothing_mode, color_preference)
        except requests.HTTPError as exc:
            st.error(f"Could not generate outfit: {exc.response.text}")
    close_panel()

    result = st.session_state.get("outfit_result")
    if not result:
        st.info("Run the planner to see a visual outfit suggestion.")
        return

    st.markdown("### Visual Outfit")
    visual = result.get("outfit_visual", {})
    top_col, bottom_col, shoes_col = st.columns(3)
    with top_col:
        render_image_card(visual.get("top"), "Top")
    with bottom_col:
        render_image_card(visual.get("bottom"), "Bottom")
    with shoes_col:
        render_image_card(visual.get("shoes"), "Shoes")

    accessories = visual.get("accessories", [])
    if accessories:
        st.markdown("### Accessories")
        accessory_cols = st.columns(min(3, len(accessories)))
        for index, item in enumerate(accessories):
            with accessory_cols[index % len(accessory_cols)]:
                render_image_card(item, f"Accessory {index + 1}")

    summary_col, action_col = st.columns([2, 1])
    with summary_col:
        open_panel()
        outfit = result["suggested_outfit"]
        st.markdown("### Outfit Summary")
        st.write(f"Top: {outfit.get('top') or 'Not available'}")
        st.write(f"Bottom: {outfit.get('bottom') or 'Not available'}")
        st.write(f"Shoes: {outfit.get('shoes') or 'Not available'}")
        st.write(f"Accessories: {', '.join(outfit.get('accessories') or []) or 'None selected'}")
        close_panel()
    with action_col:
        open_panel()
        st.markdown("### Action")
        if st.button("Mark This as Worn Today"):
            try:
                mark_outfit_as_worn()
            except requests.HTTPError as exc:
                st.error(f"Could not save outfit history: {exc.response.text}")
        close_panel()

    open_panel()
    st.markdown("### Why This Works")
    st.write(result["reasoning"])
    st.caption(f"Confidence score: {result.get('confidence_score', 0.82)}")
    weather = result["weather"]
    st.caption(f"Weather: {weather['city']} | {weather['temperature_c']} C | {weather['condition']} | {weather['recommendation']}")
    close_panel()

    st.markdown("### Missing Items")
    if result["missing_items"]:
        for item in result["missing_items"]:
            st.write(f"- {item}")
    else:
        st.success("No major gaps detected.")

    st.markdown("### Outfit Shopping Suggestions")
    if not result["shopping_suggestions"]:
        st.info("No missing-item shopping suggestions for this outfit.")
    else:
        for suggestion in result["shopping_suggestions"]:
            open_panel()
            st.markdown(f"**{suggestion['item_name']}**")
            st.write(suggestion["search_query"])
            st.markdown(f"[Amazon]({suggestion['amazon_link']}) | [Myntra]({suggestion['myntra_link']}) | [Ajio]({suggestion.get('ajio_link', '#')})")
            close_panel()


def render_chat_message(role: str, text: str, user_message: bool = False):
    css_class = "cm-chat-bubble cm-chat-user" if user_message else "cm-chat-bubble"
    st.markdown(
        f"""
        <div class="{css_class}">
            <div class="cm-chat-role">{role}</div>
            <div>{text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def parse_price_value(price_text: str) -> float | None:
    if not price_text:
        return None
    cleaned = re.sub(r"[^0-9.]", "", price_text.replace(",", ""))
    try:
        return float(cleaned) if cleaned else None
    except ValueError:
        return None


def palette_match_score(title: str, palette: list[str]) -> int:
    lowered = title.lower()
    return sum(1 for color in palette if color.lower() in lowered)


def rating_value(product: dict) -> float:
    try:
        return float(product.get("rating") or 0)
    except (TypeError, ValueError):
        return 0.0


def review_value(product: dict) -> int:
    try:
        cleaned = re.sub(r"[^0-9]", "", str(product.get("review_count") or ""))
        return int(cleaned) if cleaned else 0
    except (TypeError, ValueError):
        return 0


def best_rated_score(product: dict) -> tuple[float, int]:
    return (rating_value(product), review_value(product))


def best_palette_score(product: dict, palette: list[str]) -> tuple[int, float]:
    return (palette_match_score(product.get("title", ""), palette), rating_value(product))


def render_product_card(product: dict, button_key: str):
    open_panel()
    if product.get("thumbnail_url"):
        try:
            st.image(product["thumbnail_url"], use_column_width=True)
        except Exception:
            pass
    st.markdown(f"**{product['title']}**")
    meta = " | ".join(
        part
        for part in [
            product.get("source", ""),
            product.get("price", ""),
            f"Rating: {product['rating']}" if product.get("rating") else "",
        ]
        if part
    )
    if meta:
        st.caption(meta)
    if product.get("description"):
        st.write(product["description"])
    else:
        st.write("Curated by ClosetMind based on your request and style profile.")
    st.caption(f"Reference: {product.get('source', 'Marketplace')}")
    if product.get("product_url"):
        st.link_button("Open Source", product["product_url"], key=button_key, use_container_width=True)
    close_panel()


def comparison_badges(product: dict, best_rated: dict | None, lowest_price: dict | None, best_palette_match: dict | None) -> list[str]:
    badges: list[str] = []
    if best_rated and product.get("product_url") == best_rated.get("product_url"):
        badges.append("Best Rated")
    if lowest_price and product.get("product_url") == lowest_price.get("product_url"):
        badges.append("Best Value")
    if best_palette_match and product.get("product_url") == best_palette_match.get("product_url"):
        badges.append("Best Choice For Your Palette")
    return badges


def render_assistant_results(result: dict):
    matched_items = result.get("matched_items", [])
    if matched_items:
        with st.expander(f"Wardrobe matches ({len(matched_items)})", expanded=True):
            item_cols = st.columns(2)
            for item_index, item in enumerate(matched_items):
                with item_cols[item_index % len(item_cols)]:
                    render_image_card(item, item["type"].title())

    visual = result.get("outfit_visual", {})
    if visual:
        with st.expander("Outfit preview", expanded=True):
            preview_cols = st.columns(3)
            with preview_cols[0]:
                render_image_card(visual.get("top"), "Top")
            with preview_cols[1]:
                render_image_card(visual.get("bottom"), "Bottom")
            with preview_cols[2]:
                render_image_card(visual.get("shoes"), "Shoes")

    suggestions = result.get("shopping_suggestions", [])
    if suggestions:
        with st.expander(f"Shopping support ({len(suggestions)})", expanded=False):
            for suggestion in suggestions:
                st.markdown(f"**{suggestion['item_name']}**")
                st.caption(suggestion["search_query"])
                st.markdown(
                    f"[Amazon]({suggestion['amazon_link']}) | [Myntra]({suggestion['myntra_link']}) | [Ajio]({suggestion.get('ajio_link', '#')})"
                )

    live_products = result.get("live_products", [])
    if live_products:
        with st.expander(f"Popular product picks ({len(live_products)})", expanded=True):
            product_cols = st.columns(2)
            for index, product in enumerate(live_products):
                with product_cols[index % len(product_cols)]:
                    render_product_card(product, f"assistant_product_{index}")
    elif result.get("intent") == "shopping_request":
        st.caption("Live product cards need shopping API data. Marketplace links are still ready below.")


def render_assistant_shop_showcase():
    result = st.session_state.get("assistant_main_result")
    if not result:
        return
    live_products = result.get("live_products", [])
    st.markdown("### Assistant Curated Products")
    st.caption(result.get("answer", "ClosetMind prepared shopping help for your request."))
    if not live_products:
        if result.get("shopping_suggestions"):
            open_panel()
            st.markdown("**Marketplace fallback**")
            st.caption("Live product data is unavailable right now, so ClosetMind is showing backup marketplace links.")
            for suggestion in result["shopping_suggestions"]:
                st.markdown(f"**{suggestion['item_name']}**")
                st.caption(suggestion["search_query"])
                st.markdown(
                    f"[Amazon]({suggestion['amazon_link']}) | [Myntra]({suggestion['myntra_link']}) | [Ajio]({suggestion.get('ajio_link', '#')})"
                )
            close_panel()
        return

    profile = st.session_state.get("profile") or {}
    palette = profile.get("best_colors", [])
    rated_products = [product for product in live_products if product.get("rating")]
    priced_products = [product for product in live_products if parse_price_value(product.get("price", "")) is not None]
    best_rated = max(rated_products, key=best_rated_score, default=None)
    lowest_price = min(priced_products, key=lambda product: parse_price_value(product.get("price", "")), default=None)
    best_palette_match = max(live_products, key=lambda product: best_palette_score(product, palette), default=None)

    highlight_cols = st.columns(3)
    highlight_data = [
        ("Best Rated", best_rated),
        ("Lowest Price", lowest_price),
        ("Best For Your Palette", best_palette_match),
    ]
    for index, (label, product) in enumerate(highlight_data):
        with highlight_cols[index]:
            if product:
                st.markdown(f"**{label}**")
                render_product_card(product, f"highlight_{label.lower().replace(' ', '_')}")
            else:
                open_panel()
                st.markdown(f"**{label}**")
                st.caption("Not enough data from the shopping feed yet.")
                close_panel()

    st.markdown("### Quick Comparison")
    comparison_candidates = [product for product in [best_rated, lowest_price, best_palette_match] if product]
    seen_urls: set[str] = set()
    unique_candidates: list[dict] = []
    for product in comparison_candidates:
        product_url = product.get("product_url", "")
        if product_url and product_url not in seen_urls:
            seen_urls.add(product_url)
            unique_candidates.append(product)
    if unique_candidates:
        comparison_cols = st.columns(len(unique_candidates))
        for index, product in enumerate(unique_candidates):
            with comparison_cols[index]:
                badges = comparison_badges(product, best_rated, lowest_price, best_palette_match)
                open_panel()
                st.markdown(f"**{product['title']}**")
                if badges:
                    st.caption(" | ".join(badges))
                st.write(f"Price: {product.get('price') or 'N/A'}")
                st.write(f"Rating: {product.get('rating') or 'N/A'}")
                st.write(f"Palette match: {palette_match_score(product.get('title', ''), palette)}")
                st.write(f"Description: {product.get('description') or 'No description available.'}")
                if product.get("product_url"):
                    st.link_button("Open Source", product["product_url"], key=f"compare_{index}", use_container_width=True)
                close_panel()
    else:
        st.caption("Comparison cards will appear when enough live product data is available.")

    st.markdown("### All Recommended Products")
    product_cols = st.columns(2)
    for index, product in enumerate(live_products):
        with product_cols[index % len(product_cols)]:
            render_product_card(product, f"shop_grid_{index}")


def _old_render_floating_assistant():
    return
    with st.popover("🤖", help="Ask ClosetMind"):
        st.markdown("### ClosetMind Chat")
        st.markdown('<div class="cm-chat-hint">Ask about your wardrobe, colors, outfits, or items to buy.</div>', unsafe_allow_html=True)
        st.session_state["assistant_city"] = st.text_input(
            "City",
            value=st.session_state.get("assistant_city", "Delhi"),
            key="floating_assistant_city",
        )
        city = st.session_state["assistant_city"]

        messages = st.session_state.get("assistant_messages", [])
        if not messages:
            st.caption("Try: Show me white shirts")
            st.caption("Try: Do I have black or white clothes?")
            st.caption("Try: I want an office outfit")

        for index, message in enumerate(messages[-6:]):
            is_user = message["role"] == "You"
            render_chat_message(message["role"], message["text"], user_message=is_user)
            result = message.get("result")
            if result:
                st.session_state["assistant_main_result"] = result
                render_assistant_results(result)
                if result.get("needs_shopping_help") and result.get("shopping_query"):
                    button_key = f"shop_help_{index}_{result['shopping_query']}"
                    if st.button(f"Yes, fetch shopping options for {result['shopping_query']}", key=button_key):
                        try:
                            shopping_result = ask_assistant_to_shop(result["shopping_query"])
                            st.session_state["assistant_main_result"] = shopping_result
                            st.session_state["assistant_messages"].append(
                                {"role": "You", "text": f"Yes, help me buy {result['shopping_query']}", "result": None}
                            )
                            st.session_state["assistant_messages"].append(
                                {"role": "ClosetMind", "text": shopping_result["answer"], "result": shopping_result}
                            )
                            st.rerun()
                        except requests.HTTPError as exc:
                            st.error(f"Shopping helper failed: {exc.response.text}")

        with st.form("assistant_popover_form", clear_on_submit=True):
            message = st.text_input("Message", placeholder="Do I have white shirts?")
            send = st.form_submit_button("Send")
            if send and message.strip():
                try:
                    result = ask_assistant(message.strip(), city)
                    st.session_state["assistant_main_result"] = result
                    st.session_state["assistant_messages"].append({"role": "You", "text": message.strip(), "result": None})
                    st.session_state["assistant_messages"].append({"role": "ClosetMind", "text": result["answer"], "result": result})
                    st.rerun()
                except requests.HTTPError as exc:
                    st.error(f"Assistant request failed: {exc.response.text}")

        if messages and st.button("Clear chat", key="clear_assistant_chat"):
            st.session_state["assistant_messages"] = []
            st.session_state["assistant_main_result"] = None
            st.rerun()


def render_history():
    render_hero("Wear History", "Open any saved day to revisit exactly what was worn.")
    history = st.session_state.get("outfit_history", [])
    if not history:
        st.info("Mark an outfit as worn to build your history.")
        return

    label = st.session_state.get("selected_history_label")
    selected = next((entry for entry in history if f"{entry['worn_on']} | {entry['occasion']}" == label), history[0])

    st.markdown(f"### {selected['worn_on']} - {selected['occasion']}")
    st.caption(f"Style preference: {selected['style_preference']}")
    visual = selected.get("outfit_visual", {})

    top_col, bottom_col, shoes_col = st.columns(3)
    with top_col:
        render_image_card(visual.get("top"), "Top")
    with bottom_col:
        render_image_card(visual.get("bottom"), "Bottom")
    with shoes_col:
        render_image_card(visual.get("shoes"), "Shoes")

    accessories = visual.get("accessories", [])
    if accessories:
        st.markdown("### Accessories")
        accessory_cols = st.columns(min(3, len(accessories)))
        for index, item in enumerate(accessories):
            with accessory_cols[index % len(accessory_cols)]:
                render_image_card(item, f"Accessory {index + 1}")

    st.markdown("### Saved Dates")
    grid = st.columns(2)
    for index, entry in enumerate(history[:10]):
        with grid[index % 2]:
            if st.button(f"{entry['worn_on']} | {entry['occasion']}", key=f"history_{entry['history_id']}"):
                st.session_state["selected_history_label"] = f"{entry['worn_on']} | {entry['occasion']}"
                st.rerun()


def render_floating_assistant():
    with st.popover("🤖", help="Ask ClosetMind"):
        st.markdown("### ClosetMind Chat")
        st.markdown('<div class="cm-chat-hint">Ask about your wardrobe, products to buy, or style ideas.</div>', unsafe_allow_html=True)
        st.session_state["assistant_city"] = st.text_input(
            "City",
            value=st.session_state.get("assistant_city", "Delhi"),
            key="floating_assistant_city",
        )
        city = st.session_state["assistant_city"]

        messages = st.session_state.get("assistant_messages", [])
        if not messages:
            st.caption("Try: Show me lipsticks for warm skin tone")
            st.caption("Try: I need red tops for women")
            st.caption("Try: Do I have black jeans?")

        with st.form("assistant_popover_form", clear_on_submit=True):
            message = st.text_input("Message", placeholder="Show me products for warm skin tone")
            send = st.form_submit_button("Send")
        if send and message.strip():
            try:
                with st.spinner("ClosetMind is thinking..."):
                    result = ask_assistant(message.strip(), city)
                st.session_state["assistant_main_result"] = result
                st.session_state["assistant_messages"].append({"role": "You", "text": message.strip(), "result": None})
                st.session_state["assistant_messages"].append({"role": "ClosetMind", "text": result["answer"], "result": result})
                if result.get("intent") == "shopping_request" or result.get("live_products"):
                    st.session_state["nav"] = "Things You Can Buy"
            except requests.HTTPError as exc:
                st.error(f"Assistant request failed: {exc.response.text}")

        messages = st.session_state.get("assistant_messages", [])
        for index, message in enumerate(messages[-6:]):
            is_user = message["role"] == "You"
            render_chat_message(message["role"], message["text"], user_message=is_user)
            result = message.get("result")
            if result:
                st.caption(result.get("intent", "").replace("_", " ").title())
                render_assistant_results(result)
                if result.get("live_products"):
                    st.success(f"{len(result['live_products'])} curated products are ready in Things You Can Buy.")
                if result.get("needs_shopping_help") and result.get("shopping_query"):
                    button_key = f"shop_help_{index}_{result['shopping_query']}"
                    if st.button(f"Show buying options for {result['shopping_query']}", key=button_key):
                        try:
                            with st.spinner("Curating products..."):
                                shopping_result = ask_assistant_to_shop(result["shopping_query"])
                            st.session_state["assistant_main_result"] = shopping_result
                            st.session_state["assistant_messages"].append({"role": "You", "text": f"Yes, show products for {result['shopping_query']}", "result": None})
                            st.session_state["assistant_messages"].append({"role": "ClosetMind", "text": shopping_result["answer"], "result": shopping_result})
                            st.session_state["nav"] = "Things You Can Buy"
                            render_chat_message("You", f"Yes, show products for {result['shopping_query']}", user_message=True)
                            render_chat_message("ClosetMind", shopping_result["answer"])
                            render_assistant_results(shopping_result)
                        except requests.HTTPError as exc:
                            st.error(f"Shopping helper failed: {exc.response.text}")

        if messages and st.button("Clear chat", key="clear_assistant_chat"):
            st.session_state["assistant_messages"] = []
            st.session_state["assistant_main_result"] = None
            st.rerun()


def render_style_shop():
    render_hero("Things You Can Buy", "Complementary pieces curated to work with your wardrobe, palette, and live shopping requests.")
    result = st.session_state.get("assistant_main_result")
    if result and (result.get("live_products") or result.get("shopping_suggestions")):
        render_assistant_shop_showcase()
        st.markdown("### More ClosetMind Ideas")
    suggestions = st.session_state.get("style_shop", [])
    if not suggestions:
        st.info("Add a few wardrobe items first, then refresh data to get shopping ideas.")
        return

    cards = st.columns(2)
    for index, suggestion in enumerate(suggestions):
        with cards[index % 2]:
            open_panel()
            st.markdown(f"### {suggestion['item_name']}")
            st.write(f"Idea: {suggestion['search_query']}")
            st.markdown(f"[Amazon]({suggestion['amazon_link']}) | [Myntra]({suggestion['myntra_link']}) | [Ajio]({suggestion.get('ajio_link', '#')})")
            st.caption("Suggested to complement your current wardrobe rather than duplicate it.")
            close_panel()


def main():
    inject_styles()
    init_state()

    if not st.session_state["token"]:
        render_auth()
        return

    if not st.session_state["wardrobe_items"]:
        fetch_wardrobe()
    if not st.session_state["outfit_history"]:
        fetch_history()
    if not st.session_state["style_shop"]:
        fetch_style_shop()
    if st.session_state["profile"] is None:
        fetch_profile()
    if (st.session_state.get("user") or {}).get("role") == "designer" and st.session_state.get("designer_dashboard") is None:
        try:
            fetch_designer_dashboard()
        except requests.HTTPError:
            st.session_state["designer_dashboard"] = None

    render_top_navigation()
    render_topbar()
    render_floating_assistant()

    if st.session_state["nav"] == "Home":
        render_home()
    elif st.session_state["nav"] == "Outfit Planner":
        render_planner()
    elif st.session_state["nav"] == "Wardrobe":
        render_wardrobe()
    elif st.session_state["nav"] == "Color Palette":
        render_profile()
    elif st.session_state["nav"] == "History":
        render_history()
    elif st.session_state["nav"] == "Suggestions":
        render_style_shop()
    else:
        render_designer_space()


if __name__ == "__main__":
    main()
