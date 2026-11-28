import streamlit as st
import random
import time
from pathlib import Path

# =====================
# ページ設定
# =====================

st.set_page_config(
    page_title="Pachi Slot Rush",
    page_icon="🎰",
    layout="wide",
)

# =====================
# CSS読み込み
# =====================

css_file = Path("assets/style.css")

if css_file.exists():
    with open(css_file, encoding="utf-8") as f:
        st.markdown(
            f"<style>{f.read()}</style>",
            unsafe_allow_html=True,
        )

# =====================
# 初期値
# =====================

DEFAULTS = {
    "money": 1000,
    "level": 1,
    "exp": 0,
    "jackpot": 0,
    "chance_spins": 0,
    "combo": 0,
    "auto_fire": False,
    "achievements": [],
    "reels": [],
    "last_result": "",
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

# =====================
# 定数
# =====================

SYMBOLS = ["🍒", "🍋", "🔔", "⭐", "7️⃣"]

REWARDS = {
    "🍒": 100,
    "🍋": 150,
    "🔔": 300,
    "⭐": 1000,
    "7️⃣": 5000,
}

# =====================
# 実績解除
# =====================

def unlock_achievement(name):
    if name not in st.session_state.achievements:
        st.session_state.achievements.append(name)
        st.toast(f"🏆 {name}")

# =====================
# レア玉抽選
# =====================

def roll_ball():
    r = random.random()

    if r < 0.80:
        return "⚪", 1

    if r < 0.92:
        return "🔵", 2

    if r < 0.98:
        return "🟣", 5

    return "🟡", 20

# =====================
# シンボル抽選
# =====================

def roll_symbol():

    if st.session_state.chance_spins > 0:
        return random.choices(
            SYMBOLS,
            weights=[10, 10, 20, 25, 35],
        )[0]

    return random.choice(SYMBOLS)

# =====================
# 経験値
# =====================

def gain_exp(amount=10):

    st.session_state.exp += amount

    while True:

        required = (
            st.session_state.level * 100
        )

        if st.session_state.exp < required:
            break

        st.session_state.exp -= required
        st.session_state.level += 1

        st.toast(
            f"🔥 LEVEL UP Lv.{st.session_state.level}"
        )

        if st.session_state.level >= 10:
            unlock_achievement("Lv10到達")

# =====================
# スロット判定
# =====================

def check_slot():

    reels = st.session_state.reels

    if len(reels) != 3:
        return

    a = reels[0]
    b = reels[1]
    c = reels[2]

    if (
        a["symbol"] ==
        b["symbol"] ==
        c["symbol"]
    ):

        symbol = a["symbol"]

        reward = (
            REWARDS[symbol]
            * a["multiplier"]
            * b["multiplier"]
            * c["multiplier"]
        )

        st.session_state.money += reward
        st.session_state.combo += 1

        result = (
            f"{symbol}{symbol}{symbol}"
            f" +{reward:,} Coins"
        )

        # コンボ

        if st.session_state.combo >= 5:

            combo_bonus = reward * 10

            st.session_state.money += combo_bonus

            result += (
                f"\n🔥 COMBO BONUS "
                f"+{combo_bonus:,}"
            )

            st.session_state.combo = 0

            unlock_achievement("5コンボ達成")

        # ジャックポット

        if symbol == "7️⃣":

            st.session_state.jackpot += 1
            st.session_state.chance_spins = 30

            st.balloons()

            unlock_achievement(
                "初ジャックポット"
            )

        else:
            st.snow()

        st.session_state.last_result = result

    else:

        st.session_state.combo = 0

# =====================
# 発射
# =====================

def fire():

    ball, multiplier = roll_ball()
    symbol = roll_symbol()

    st.session_state.reels.append(
        {
            "ball": ball,
            "symbol": symbol,
            "multiplier": multiplier,
        }
    )

    if len(st.session_state.reels) > 3:
        st.session_state.reels.pop(0)

    if ball == "🟡":
        unlock_achievement("金玉初出現")

    gain_exp()
    check_slot()

    if st.session_state.chance_spins > 0:
        st.session_state.chance_spins -= 1

# =====================
# ヘッダー
# =====================

st.title("🎰 Pachi Slot Rush")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "💰 Coin",
    f"{st.session_state.money:,}"
)

c2.metric(
    "⭐ Level",
    st.session_state.level
)

c3.metric(
    "🎰 Jackpot",
    st.session_state.jackpot
)

c4.metric(
    "🔥 Combo",
    st.session_state.combo
)

# =====================
# 経験値バー
# =====================

required_exp = (
    st.session_state.level * 100
)

exp_ratio = min(
    st.session_state.exp / required_exp,
    1.0
)

st.write(
    f"EXP : "
    f"{st.session_state.exp}"
    f" / "
    f"{required_exp}"
)

st.progress(exp_ratio)

# =====================
# 確変表示
# =====================

if st.session_state.chance_spins > 0:

    st.warning(
        f"🔥 確変中 "
        f"{st.session_state.chance_spins}回"
    )

# =====================
# ボタン
# =====================

left, right = st.columns(2)

with left:

    if st.button(
        "🎱 発射",
        use_container_width=True
    ):
        fire()

with right:

    st.session_state.auto_fire = st.toggle(
        "🤖 オート発射",
        value=st.session_state.auto_fire,
        disabled=(
            st.session_state.level < 10
        ),
    )

    if st.session_state.level < 10:
        st.caption("Lv10で解放")

# =====================
# スロット表示
# =====================

st.divider()

st.subheader("🎰 SLOT")

cols = st.columns(3)

for i in range(3):

    with cols[i]:

        if i < len(st.session_state.reels):

            reel = st.session_state.reels[i]

            st.markdown(
                f"""
                <div style="
                    text-align:center;
                    font-size:70px;
                ">
                    {reel['ball']}
                    <br>
                    {reel['symbol']}
                </div>
                """,
                unsafe_allow_html=True,
            )

        else:

            st.markdown(
                """
                <div style="
                    text-align:center;
                    font-size:70px;
                ">
                    ❓
  </div>
                """,
                unsafe_allow_html=True,
            )

# =====================
# 結果表示
# =====================

if st.session_state.last_result:

    st.success(
        st.session_state.last_result
    )

# =====================
# 実績
# =====================

st.divider()

st.subheader("🏆 Achievements")

if st.session_state.achievements:

    for achievement in st.session_state.achievements:
        st.success(achievement)

else:

    st.info("まだ実績はありません")

# =====================
# リセット
# =====================

st.divider()

if st.button("🔄 リセット"):

    for key, value in DEFAULTS.items():

        if isinstance(value, list):
            st.session_state[key] = []
        else:
            st.session_state[key] = value

    st.rerun()

# =====================
# オート発射
# =====================

if (
    st.session_state.auto_fire
    and st.session_state.level >= 10
):

    time.sleep(0.3)

    fire()

    st.rerun()
