import copy
import json
import random
import time
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="Pachi Slot Rush",
    page_icon="🎰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================
# CSS
# =========================================================
CSS_PATH = Path(__file__).parent / "assets" / "style.css"
if CSS_PATH.exists():
    st.markdown(
        f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>",
        unsafe_allow_html=True,
    )

# =========================================================
# Game constants
# =========================================================
SYMBOLS = ["🍒", "🍋", "🔔", "⭐", "7️⃣"]
SYMBOL_LABELS = {
    "🍒": "CHERRY",
    "🍋": "LEMON",
    "🔔": "BELL",
    "⭐": "STAR",
    "7️⃣": "SEVEN",
}
BASE_REWARDS = {
    "🍒": 120,
    "🍋": 180,
    "🔔": 450,
    "⭐": 1_500,
    "7️⃣": 8_000,
}
MODE_INFO = {
    "normal": {"name": "NORMAL", "icon": "🌙", "class": "mode-normal"},
    "kakuhen": {"name": "jackpot mode", "icon": "🔥", "class": "mode-kakuhen"},
    "super": {"name": "Super Jackpot", "icon": "⚡", "class": "mode-super"},
    "fever": {"name": "FEVER TIME", "icon": "🌈", "class": "mode-fever"},
}

DEFAULT_STATE = {
    "coins": 2_500,
    "level": 1,
    "exp": 0,
    "total_shots": 0,
    "total_winnings": 0,
    "jackpots": 0,
    "super_jackpots": 0,
    "combo": 0,
    "best_combo": 0,
    "mode": "normal",
    "mode_spins": 0,
    "reels": [],
    "last_result": "Start Game！",
    "last_result_kind": "info",
    "last_ball": "⚪",
    "last_reward": 0,
    "achievements": [],
    "auto_fire": False,
    "upgrades": {
        "rare_luck": 0,
        "payout": 0,
        "mode_extension": 0,
        "auto_speed": 0,
    },
}

ACHIEVEMENTS = {
    "first_shot": ("🎯", "The First Shot", "Firing a ball for the first time"),
    "first_win": ("🎊", "First Win", "Getting three of the same symbol for the first time"),
    "gold_ball": ("🟡", "Golden Shine", "Get the golden balls"),
    "level_10": ("⭐", "Rookie Graduation", "Reach level 10"),
    "level_25": ("🌟", "Skilled player", "Reach level 25"),
    "jackpot": ("7️⃣", "JACKPOT!", "Match three 7s"),
    "super_jackpot": ("💎", "SUPER JACKPOT", "Fill up the JACKPOT gauge"),
    "combo_5": ("🔥", "Combo Master", "Get a 5-hit combo"),
    "millionaire": ("👑", "Coin King", "Have 1 million coins"),
}

SHOP = {
    "rare_luck": {
        "name": "Luck with rare orbs",
        "icon": "🟡",
        "description": "Increases the appearance rates of blue, purple, and gold balls",
        "base_cost": 2_000,
        "max_level": 10,
    },
    "payout": {
        "name": "Dividend Boost",
        "icon": "💰",
        "description": "Increase all winning payouts by 15% each.",
        "base_cost": 3_000,
        "max_level": 10,
    },
    "mode_extension": {
        "name": "Mode Extension",
        "icon": "🔥",
        "description": "Increase the number of times the jackpot mode continues by 2 each.",
        "base_cost": 4_000,
        "max_level": 10,
    },
    "auto_speed": {
        "name": "Auto Speed",
        "icon": "🤖",
        "description": "Shortens the wait time for auto fire",
        "base_cost": 5_000,
        "max_level": 6,
    },
}

# =========================================================
# State helpers
# =========================================================
def reset_game() -> None:
    for key, value in DEFAULT_STATE.items():
        st.session_state[key] = copy.deepcopy(value)


def initialize_state() -> None:
    for key, value in DEFAULT_STATE.items():
        if key not in st.session_state:
            st.session_state[key] = copy.deepcopy(value)

    # Old save compatibility
    for key, value in DEFAULT_STATE["upgrades"].items():
        st.session_state.upgrades.setdefault(key, value)


def unlock(achievement_id: str) -> None:
    if achievement_id not in st.session_state.achievements:
        st.session_state.achievements.append(achievement_id)
        icon, name, _ = ACHIEVEMENTS[achievement_id]
        st.toast(f"Achievement Unlocked: {name}", icon=icon)


def required_exp(level: int) -> int:
    return 80 + level * 40


def add_exp(amount: int) -> None:
    st.session_state.exp += amount
    while st.session_state.exp >= required_exp(st.session_state.level):
        st.session_state.exp -= required_exp(st.session_state.level)
        st.session_state.level += 1
        st.toast(f"LEVEL UP! Lv.{st.session_state.level}", icon="⭐")

    if st.session_state.level >= 10:
        unlock("level_10")
    if st.session_state.level >= 25:
        unlock("level_25")


def current_mode() -> dict:
    return MODE_INFO.get(st.session_state.mode, MODE_INFO["normal"])


def shop_cost(upgrade_key: str) -> int:
    data = SHOP[upgrade_key]
    level = st.session_state.upgrades[upgrade_key]
    return int(data["base_cost"] * (1.75**level))


def buy_upgrade(upgrade_key: str) -> None:
    data = SHOP[upgrade_key]
    level = st.session_state.upgrades[upgrade_key]
    if level >= data["max_level"]:
        st.toast("You're already at the max level", icon="✅")
        return

    cost = shop_cost(upgrade_key)
    if st.session_state.coins < cost:
        st.toast("You don't have enough coins", icon="💸")
        return

    st.session_state.coins -= cost
    st.session_state.upgrades[upgrade_key] += 1
    st.toast(f"Strengthened {data['name']}", icon=data["icon"])


# =========================================================
# Lottery and game logic
# =========================================================
def roll_ball() -> tuple[str, int, str]:
    luck = st.session_state.upgrades["rare_luck"]
    gold = 0.015 + luck * 0.0035
    purple = 0.055 + luck * 0.006
    blue = 0.15 + luck * 0.008
    normal = max(0.35, 1.0 - gold - purple - blue)

    ball = random.choices(
        ["⚪", "🔵", "🟣", "🟡"],
        weights=[normal, blue, purple, gold],
        k=1,
    )[0]
    return {
        "⚪": ("⚪", 1, "normal-ball"),
        "🔵": ("🔵", 2, "blue-ball"),
        "🟣": ("🟣", 5, "purple-ball"),
        "🟡": ("🟡", 15, "gold-ball"),
    }[ball]


def symbol_weights() -> list[int]:
    mode = st.session_state.mode
    if mode == "kakuhen":
        return [22, 20, 20, 20, 18]
    if mode == "super":
        return [16, 16, 20, 23, 25]
    if mode == "fever":
        return [8, 8, 17, 27, 40]
    return [30, 27, 21, 15, 7]


def roll_symbol() -> str:
    return random.choices(SYMBOLS, weights=symbol_weights(), k=1)[0]


def activate_mode(mode: str, base_spins: int) -> None:
    extension = st.session_state.upgrades["mode_extension"] * 2
    new_spins = base_spins + extension
    mode_rank = {"normal": 0, "kakuhen": 1, "super": 2, "fever": 3}

    if mode_rank[mode] >= mode_rank.get(st.session_state.mode, 0):
        st.session_state.mode = mode
        st.session_state.mode_spins = max(st.session_state.mode_spins, new_spins)
    else:
        st.session_state.mode_spins += max(1, new_spins // 3)


def award_super_jackpot() -> None:
    reward = int(100_000 * (1 + st.session_state.upgrades["payout"] * 0.15))
    st.session_state.coins += reward
    st.session_state.total_winnings += reward
    st.session_state.super_jackpots += 1
    st.session_state.jackpots = 0
    st.session_state.last_reward += reward
    st.session_state.last_result += f" / 💎 SUPER JACKPOT +{reward:,}"
    activate_mode("fever", 35)
    unlock("super_jackpot")
    st.balloons()


def evaluate_reels() -> None:
    reels = st.session_state.reels
    st.session_state.last_reward = 0

    if len(reels) < 3:
        st.session_state.last_result = "Just a little more and the three reels will line up…"
        st.session_state.last_result_kind = "info"
        return

    symbols = [reel["symbol"] for reel in reels]
    if len(set(symbols)) != 1:
        st.session_state.combo = 0
        st.session_state.last_result = (
            f"{''.join(symbols)}  So close! The reel will update with the next spin!"
        )
        st.session_state.last_result_kind = "miss"
        return

    symbol = symbols[0]
    ball_multiplier = 1
    for reel in reels:
        ball_multiplier *= reel["multiplier"]

    payout_boost = 1 + st.session_state.upgrades["payout"] * 0.15
    mode_boost = {"normal": 1.0, "kakuhen": 1.25, "super": 1.75, "fever": 2.5}[
        st.session_state.mode
    ]
    st.session_state.combo += 1
    st.session_state.best_combo = max(
        st.session_state.best_combo, st.session_state.combo
    )
    combo_boost = 1 + min(st.session_state.combo - 1, 10) * 0.25

    reward = int(
        BASE_REWARDS[symbol]
        * ball_multiplier
        * payout_boost
        * mode_boost
        * combo_boost
    )
    st.session_state.coins += reward
    st.session_state.total_winnings += reward
    st.session_state.last_reward = reward
    st.session_state.last_result = (
        f"{symbol}{symbol}{symbol} {SYMBOL_LABELS[symbol]} WIN! +{reward:,} COINS"
    )
    st.session_state.last_result_kind = "win"
    unlock("first_win")

    if st.session_state.combo >= 5:
        unlock("combo_5")

    if symbol == "🔔":
        activate_mode("kakuhen", 18)
        st.session_state.last_result += " / 🔥 Entering a jackpot mode"
    elif symbol == "⭐":
        activate_mode("super", 20)
        st.session_state.last_result += " / ⚡ Entering super jackpot mode"
    elif symbol == "7️⃣":
        st.session_state.jackpots += 1
        activate_mode("fever", 25)
        st.session_state.last_result += " / 🌈 Entering FEVER TIME"
        unlock("jackpot")
        st.balloons()

        if st.session_state.jackpots >= 5:
            award_super_jackpot()


def fire() -> None:
    # Consume one mode turn before possible mode reactivation.
    if st.session_state.mode != "normal" and st.session_state.mode_spins > 0:
        st.session_state.mode_spins -= 1
        if st.session_state.mode_spins <= 0:
            st.session_state.mode = "normal"
            st.session_state.mode_spins = 0

    ball, multiplier, css_class = roll_ball()
    symbol = roll_symbol()
    st.session_state.reels.append(
        {
            "ball": ball,
            "multiplier": multiplier,
            "ball_class": css_class,
            "symbol": symbol,
        }
    )
    st.session_state.reels = st.session_state.reels[-3:]
    st.session_state.last_ball = ball
    st.session_state.total_shots += 1
    add_exp(12 + multiplier)

    if st.session_state.total_shots == 1:
        unlock("first_shot")
    if ball == "🟡":
        unlock("gold_ball")

    evaluate_reels()

    if st.session_state.coins >= 1_000_000:
        unlock("millionaire")


def auto_delay() -> float:
    level = st.session_state.upgrades["auto_speed"]
    return max(0.22, 1.15 - level * 0.15)


initialize_state()

# =========================================================
# Sidebar: rules, save, reset
# =========================================================
with st.sidebar:
    st.markdown("## 🎮 GAME MENU")
    st.markdown(
        "Shoot the orbs and line up the last three symbols. The multiplier for rare orbs is applied as if it were for three orbs."
    )
    st.markdown("### 🎁 Basic dividend")
    for symbol in SYMBOLS:
        st.write(f"{symbol} {SYMBOL_LABELS[symbol]}: {BASE_REWARDS[symbol]:,}")

    st.markdown("### 💾 Save data")
    save_keys = list(DEFAULT_STATE.keys())
    save_data = {key: st.session_state[key] for key in save_keys}
    st.download_button(
        "Download JSON",
        data=json.dumps(save_data, ensure_ascii=False, indent=2),
        file_name="pachi_slot_rush_save.json",
        mime="application/json",
        use_container_width=True,
    )

    uploaded = st.file_uploader("Load JSON Save Data", type=["json"])
    if uploaded is not None and st.button("Apply Save", use_container_width=True):
        try:
            loaded = json.load(uploaded)
            for key, default in DEFAULT_STATE.items():
                if key in loaded and isinstance(loaded[key], type(default)):
                    st.session_state[key] = loaded[key]
            initialize_state()
            st.success("Loaded the save data")
            st.rerun()
        except (json.JSONDecodeError, UnicodeDecodeError, TypeError):
            st.error("Please select the correct save JSON")

    st.markdown("---")
    if st.button("🔄 Reset all data", use_container_width=True):
        reset_game()
        st.rerun()

# =========================================================
# Header and status
# =========================================================
mode = current_mode()
st.markdown(
    f"""
    <section class="hero {mode['class']}">
      <div class="hero-kicker">NEON PACHINKO × SLOT</div>
      <h1>PACHI SLOT RUSH</h1>
      <p>Collect rare orbs, keep the jackpots going, and aim for the SUPER JACKPOT!</p>
      <div class="mode-pill">{mode['icon']} {mode['name']}</div>
    </section>
    """,
    unsafe_allow_html=True,
)

m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("💰 COINS", f"{st.session_state.coins:,}")
m2.metric("⭐ LEVEL", st.session_state.level)
m3.metric("🎯 SHOTS", f"{st.session_state.total_shots:,}")
m4.metric("🔥 COMBO", st.session_state.combo, f"BEST {st.session_state.best_combo}")
m5.metric("7️⃣ JACKPOT", f"{st.session_state.jackpots}/5")

exp_need = required_exp(st.session_state.level)
st.markdown(
    f"<div class='section-label'>LEVEL PROGRESS&nbsp;&nbsp; {st.session_state.exp:,} / {exp_need:,} EXP</div>",
    unsafe_allow_html=True,
)
st.progress(min(st.session_state.exp / exp_need, 1.0))

if st.session_state.mode != "normal":
    st.markdown(
        f"<div class='mode-banner {mode['class']}'>{mode['icon']} {mode['name']} Remaining {st.session_state.mode_spins} Shot</div>",
        unsafe_allow_html=True,
    )

# =========================================================
# Play area
# =========================================================
st.markdown("<div class='section-title'>🎰 NEON REELS</div>", unsafe_allow_html=True)
reel_columns = st.columns(3)
for i in range(3):
    with reel_columns[i]:
        if i < len(st.session_state.reels):
            reel = st.session_state.reels[i]
            st.markdown(
                f"""
                <div class="reel-card">
                  <div class="reel-top">REEL {i + 1}</div>
                  <div class="ball-orb {reel['ball_class']}">{reel['ball']}</div>
                  <div class="slot-symbol">{reel['symbol']}</div>
                  <div class="multiplier">BALL ×{reel['multiplier']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
                <div class="reel-card empty-reel">
                  <div class="reel-top">REEL {i + 1}</div>
                  <div class="ball-orb">⚫</div>
                  <div class="slot-symbol">❔</div>
                  <div class="multiplier">WAITING</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

result_class = {
    "info": "result-info",
    "miss": "result-miss",
    "win": "result-win",
}.get(st.session_state.last_result_kind, "result-info")
st.markdown(
    f"<div class='result-panel {result_class}'>{st.session_state.last_result}</div>",
    unsafe_allow_html=True,
)

fire_col, auto_col = st.columns([1.5, 1])
with fire_col:
    if st.button("🚀 BALL LAUNCH", use_container_width=True, type="primary"):
        fire()
        st.rerun()
with auto_col:
    auto_unlocked = st.session_state.level >= 10
    st.toggle(
        "🤖 AUTO FIRE",
        key="auto_fire",
        disabled=not auto_unlocked,
        help="Unlocked at Lv10. It will automatically fire while turned on.",
    )
    if not auto_unlocked:
        st.caption("🔒 Auto fire unlocked at Lv10")
    else:
        st.caption(f"Shot interval: {auto_delay():.2f}seconds")

st.markdown("<div class='section-label'>SUPER JACKPOT GAUGE</div>", unsafe_allow_html=True)
st.progress(min(st.session_state.jackpots / 5, 1.0))

# =========================================================
# Shop and achievements
# =========================================================
shop_tab, achievement_tab, stats_tab = st.tabs(
    ["🏪 UPGRADE SHOP", "🏆 ACHIEVEMENTS", "📊 PLAYER STATS"]
)

with shop_tab:
    st.markdown(
        "<div class='tab-intro'>Use coins to get permanent upgrades. The enhancements stay with you during the session.</div>",
        unsafe_allow_html=True,
    )
    shop_cols = st.columns(2)
    for index, (key, data) in enumerate(SHOP.items()):
        level = st.session_state.upgrades[key]
        maxed = level >= data["max_level"]
        cost = shop_cost(key) if not maxed else 0
        with shop_cols[index % 2]:
            st.markdown(
                f"""
                <div class="shop-card">
                  <div class="shop-icon">{data['icon']}</div>
                  <div>
                    <div class="shop-name">{data['name']}</div>
                    <div class="shop-level">Lv.{level} / {data['max_level']}</div>
                    <div class="shop-desc">{data['description']}</div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            label = "✅ MAX LEVEL" if maxed else f"Reinforcement  💰{cost:,}"
            st.button(
                label,
                key=f"buy_{key}",
                disabled=maxed,
                use_container_width=True,
                on_click=buy_upgrade,
                args=(key,),
            )

with achievement_tab:
    unlocked_count = len(st.session_state.achievements)
    st.markdown(
        f"<div class='tab-intro'>UNLOCKED {unlocked_count} / {len(ACHIEVEMENTS)}</div>",
        unsafe_allow_html=True,
    )
    achievement_cols = st.columns(3)
    for index, (achievement_id, values) in enumerate(ACHIEVEMENTS.items()):
        icon, name, description = values
        unlocked = achievement_id in st.session_state.achievements
        with achievement_cols[index % 3]:
            status = "UNLOCKED" if unlocked else "LOCKED"
            css = "achievement-unlocked" if unlocked else "achievement-locked"
            st.markdown(
                f"""
                <div class="achievement-card {css}">
                  <div class="achievement-icon">{icon if unlocked else '🔒'}</div>
                  <div class="achievement-name">{name}</div>
                  <div class="achievement-desc">{description}</div>
                  <div class="achievement-status">{status}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

with stats_tab:
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Total earned", f"{st.session_state.total_winnings:,}")
    s2.metric("Highest combo", st.session_state.best_combo)
    s3.metric("SUPER JACKPOT", st.session_state.super_jackpots)
    s4.metric("Achievements", f"{len(st.session_state.achievements)}/{len(ACHIEVEMENTS)}")

    st.markdown("### Current upgrade")
    for key, data in SHOP.items():
        st.write(f"{data['icon']} {data['name']}: Lv.{st.session_state.upgrades[key]}")

# =========================================================
# Auto fire: one shot per rerun
# =========================================================
if st.session_state.auto_fire and st.session_state.level >= 10:
    time.sleep(auto_delay())
    fire()
    st.rerun()
