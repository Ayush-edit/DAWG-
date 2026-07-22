"""
DAWG — RPG Life Leveling Habit Tracker
A single-file Streamlit app that gamifies your daily habits like an RPG.

Run with:
    streamlit run dawg_habit_tracker.py

Data is persisted locally in a JSON file (dawg_save_data.json) next to this
script, so your character, quests, XP, levels, and streak survive restarts.
"""

import json
import os
import uuid
from datetime import date, datetime

import streamlit as st

# --------------------------------------------------------------------------
# CONFIG
# --------------------------------------------------------------------------

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dawg_save_data.json")

ATTRIBUTES = {
    "Physical":   {"icon": "💪", "color": "#ff4d6d"},
    "Focus":      {"icon": "🎯", "color": "#3ab0ff"},
    "Mindset":    {"icon": "🧠", "color": "#b980ff"},
    "Discipline": {"icon": "🛡️", "color": "#ffb100"},
}

XP_PER_LEVEL = 100  # flat XP required per level (simple curve)

DEFAULT_QUESTS = [
    {"id": str(uuid.uuid4()), "name": "Workout / Move your body", "attribute": "Physical", "xp": 10},
    {"id": str(uuid.uuid4()), "name": "Deep work session (no phone)", "attribute": "Focus", "xp": 10},
    {"id": str(uuid.uuid4()), "name": "Read 10+ pages",             "attribute": "Mindset", "xp": 10},
    {"id": str(uuid.uuid4()), "name": "Wake up on time / no snooze","attribute": "Discipline", "xp": 10},
    {"id": str(uuid.uuid4()), "name": "Drink 2L+ water",            "attribute": "Physical", "xp": 10},
    {"id": str(uuid.uuid4()), "name": "Journal / reflect",          "attribute": "Mindset", "xp": 10},
]


# --------------------------------------------------------------------------
# PERSISTENCE
# --------------------------------------------------------------------------

def default_data():
    return {
        "attributes": {attr: {"xp": 0} for attr in ATTRIBUTES},
        "quests": DEFAULT_QUESTS,
        "date": date.today().isoformat(),
        "completed_today": [],
        "streak": 0,
        "best_streak": 0,
        "history": {},  # date -> list of completed quest ids (for reference)
    }


def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                data = json.load(f)
            # backfill any missing keys (e.g. after app updates)
            base = default_data()
            for k, v in base.items():
                if k not in data:
                    data[k] = v
            for attr in ATTRIBUTES:
                if attr not in data["attributes"]:
                    data["attributes"][attr] = {"xp": 0}
            return data
        except (json.JSONDecodeError, OSError):
            return default_data()
    return default_data()


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


def roll_day_forward_if_needed(data):
    """Check date, update streak, and reset the daily checklist on a new day."""
    today = date.today().isoformat()
    if data["date"] != today:
        quest_ids = {q["id"] for q in data["quests"]}
        completed = set(data["completed_today"])
        # Save yesterday's completion snapshot
        data["history"][data["date"]] = list(completed)

        if quest_ids and quest_ids.issubset(completed):
            data["streak"] += 1
        else:
            data["streak"] = 0
        data["best_streak"] = max(data.get("best_streak", 0), data["streak"])

        data["completed_today"] = []
        data["date"] = today
        save_data(data)
    return data


# --------------------------------------------------------------------------
# GAME LOGIC
# --------------------------------------------------------------------------

def level_info(xp):
    level = xp // XP_PER_LEVEL + 1
    xp_into_level = xp % XP_PER_LEVEL
    progress = xp_into_level / XP_PER_LEVEL
    return level, xp_into_level, XP_PER_LEVEL, progress


def toggle_quest(quest_id, attribute, xp_reward):
    data = st.session_state.data
    completed = set(data["completed_today"])
    checkbox_key = f"chk_{quest_id}"
    is_checked = st.session_state.get(checkbox_key, False)

    if is_checked and quest_id not in completed:
        data["attributes"][attribute]["xp"] += xp_reward
        completed.add(quest_id)
    elif not is_checked and quest_id in completed:
        data["attributes"][attribute]["xp"] = max(0, data["attributes"][attribute]["xp"] - xp_reward)
        completed.discard(quest_id)

    data["completed_today"] = list(completed)
    save_data(data)


def add_quest(name, attribute, xp_reward):
    data = st.session_state.data
    data["quests"].append({
        "id": str(uuid.uuid4()),
        "name": name.strip(),
        "attribute": attribute,
        "xp": xp_reward,
    })
    save_data(data)


def delete_quest(quest_id):
    data = st.session_state.data
    data["quests"] = [q for q in data["quests"] if q["id"] != quest_id]
    completed = set(data["completed_today"])
    completed.discard(quest_id)
    data["completed_today"] = list(completed)
    save_data(data)


def reset_progress():
    st.session_state.data = default_data()
    save_data(st.session_state.data)


# --------------------------------------------------------------------------
# STYLING
# --------------------------------------------------------------------------

CUSTOM_CSS = """
<style>
    .stApp {
        background: radial-gradient(circle at top, #1a1a2e 0%, #0d0d15 60%, #050508 100%);
        color: #e6e6e6;
        font-family: 'Trebuchet MS', 'Segoe UI', sans-serif;
    }
    section[data-testid="stSidebar"] {
        background: #10101c;
        border-right: 1px solid #2a2a40;
    }
    h1, h2, h3 {
        font-family: 'Georgia', serif;
        letter-spacing: 1px;
        text-shadow: 0 0 10px rgba(255,255,255,0.15);
    }
    .quest-card {
        background: linear-gradient(145deg, #171728, #0f0f1c);
        border: 1px solid #2e2e48;
        border-radius: 10px;
        padding: 10px 16px;
        margin-bottom: 8px;
    }
    .attr-card {
        background: linear-gradient(145deg, #181828, #101020);
        border: 1px solid #2e2e48;
        border-radius: 14px;
        padding: 16px;
        margin-bottom: 14px;
    }
    .rpg-bar-bg {
        background: #1e1e2e;
        border-radius: 8px;
        border: 1px solid #33334d;
        height: 18px;
        width: 100%;
        overflow: hidden;
    }
    .rpg-bar-fill {
        height: 100%;
        border-radius: 8px 0 0 8px;
        transition: width 0.4s ease;
    }
    .streak-box {
        background: linear-gradient(135deg, #ff8a00, #e52e71);
        border-radius: 14px;
        padding: 18px;
        text-align: center;
        font-size: 22px;
        font-weight: bold;
        color: white;
        box-shadow: 0 0 20px rgba(229,46,113,0.4);
    }
    div[data-baseweb="checkbox"] label {
        font-size: 16px !important;
    }
</style>
"""


def render_bar(progress, color, label):
    pct = int(progress * 100)
    st.markdown(
        f"""
        <div class="rpg-bar-bg">
            <div class="rpg-bar-fill" style="width:{pct}%; background: linear-gradient(90deg, {color}, #ffffff33);"></div>
        </div>
        <div style="font-size:12px; color:#aaaaaa; margin-top:2px;">{label}</div>
        """,
        unsafe_allow_html=True,
    )


# --------------------------------------------------------------------------
# APP
# --------------------------------------------------------------------------

st.set_page_config(page_title="DAWG — RPG Life Leveling", page_icon="⚔️", layout="wide")
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

if "data" not in st.session_state:
    st.session_state.data = load_data()

st.session_state.data = roll_day_forward_if_needed(st.session_state.data)
data = st.session_state.data

# ---- HEADER ----
st.markdown("## ⚔️ DAWG — RPG Life Leveling")
st.caption(f"Today: {datetime.now().strftime('%A, %B %d, %Y')}")

col_streak, col_overall = st.columns([1, 2])

with col_streak:
    st.markdown(
        f"""<div class="streak-box">🔥 {data['streak']} Day Streak<br>
        <span style="font-size:13px; font-weight:normal;">Best: {data.get('best_streak', 0)} days</span></div>""",
        unsafe_allow_html=True,
    )

with col_overall:
    total_xp = sum(a["xp"] for a in data["attributes"].values())
    overall_level = total_xp // (XP_PER_LEVEL * len(ATTRIBUTES)) + 1
    st.markdown(f"#### 🧙 Character Level: {overall_level}  ·  Total XP: {total_xp}")
    quest_ids_today = {q["id"] for q in data["quests"]}
    done_today = len(set(data["completed_today"]) & quest_ids_today)
    st.progress(done_today / len(quest_ids_today) if quest_ids_today else 0,
                text=f"Today's quests: {done_today}/{len(quest_ids_today)} complete")

st.markdown("---")

# ---- ATTRIBUTES ----
st.markdown("### 📊 Character Attributes")
attr_cols = st.columns(len(ATTRIBUTES))
for col, (attr, meta) in zip(attr_cols, ATTRIBUTES.items()):
    xp = data["attributes"][attr]["xp"]
    level, xp_into, xp_needed, progress = level_info(xp)
    with col:
        st.markdown(
            f"""<div class="attr-card">
                <div style="font-size:20px;">{meta['icon']} <b>{attr}</b></div>
                <div style="font-size:28px; font-weight:bold; color:{meta['color']};">Lv. {level}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        render_bar(progress, meta["color"], f"{xp_into}/{xp_needed} XP to next level")

st.markdown("---")

# ---- DAILY QUESTS ----
st.markdown("### 📜 Daily Quests")

if not data["quests"]:
    st.info("No quests yet. Add one from the sidebar to begin your journey!")

for quest in data["quests"]:
    meta = ATTRIBUTES.get(quest["attribute"], {"icon": "❔", "color": "#888"})
    checked = quest["id"] in data["completed_today"]
    q_col, del_col = st.columns([10, 1])
    with q_col:
        st.markdown('<div class="quest-card">', unsafe_allow_html=True)
        st.checkbox(
            f"{meta['icon']} {quest['name']}  ·  **+{quest['xp']} XP** ({quest['attribute']})",
            value=checked,
            key=f"chk_{quest['id']}",
            on_change=toggle_quest,
            args=(quest["id"], quest["attribute"], quest["xp"]),
        )
        st.markdown("</div>", unsafe_allow_html=True)
    with del_col:
        if st.button("🗑️", key=f"del_{quest['id']}", help="Delete quest"):
            delete_quest(quest["id"])
            st.rerun()

st.markdown("---")
st.caption("Complete **all** of today's quests before midnight to keep your streak alive.")

# --------------------------------------------------------------------------
# SIDEBAR — Quest management & settings
# --------------------------------------------------------------------------

with st.sidebar:
    st.markdown("## ⚙️ Quest Log")
    st.markdown("### ➕ Add a New Quest")
    with st.form("add_quest_form", clear_on_submit=True):
        new_name = st.text_input("Quest name", placeholder="e.g. Meditate 10 minutes")
        new_attr = st.selectbox("Attribute", list(ATTRIBUTES.keys()))
        new_xp = st.number_input("XP reward", min_value=1, max_value=100, value=10, step=5)
        submitted = st.form_submit_button("Add Quest")
        if submitted:
            if new_name.strip():
                add_quest(new_name, new_attr, int(new_xp))
                st.success(f"Quest '{new_name}' added!")
                st.rerun()
            else:
                st.warning("Give your quest a name first.")

    st.markdown("---")
    st.markdown("### 📈 Stats Overview")
    for attr, meta in ATTRIBUTES.items():
        xp = data["attributes"][attr]["xp"]
        level, _, _, _ = level_info(xp)
        st.write(f"{meta['icon']} **{attr}** — Lv.{level} ({xp} XP)")

    st.markdown("---")
    st.markdown("### 🗄️ Data")
    st.caption(f"Save file: `{os.path.basename(DATA_FILE)}`")
    if st.button("⚠️ Reset All Progress"):
        st.session_state.confirm_reset = True

    if st.session_state.get("confirm_reset"):
        st.warning("This will erase your character, XP, quests, and streak permanently.")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Yes, reset"):
                reset_progress()
                st.session_state.confirm_reset = False
                st.rerun()
        with c2:
            if st.button("Cancel"):
                st.session_state.confirm_reset = False
                st.rerun()
