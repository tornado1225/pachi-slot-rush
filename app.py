import streamlit as st
import random
import time

st.set_page_config(
    page_title="Pachi Slot Rush",
    page_icon="🎰",
    layout="wide"
)

# -------------------
# 初期化
# -------------------

defaults = {
    "money": 1000,
    "level": 1,
    "exp": 0,
    "reels": [],
    "jackpot": 0,
    "chance_spins": 0,
    "combo": 0,
    "auto_fire": False,
    "achievements": []
}

for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# -------------------
# 定数
# -------------------

SYMBOLS = [
    "🍒",
    "🍋",
    "🔔",
    "⭐",
    "7️⃣"
]

BASE_REWARDS = {
    "🍒": 100,
    "🍋": 150,
    "🔔": 300,
    "⭐": 1000,
    "7️⃣": 5000
}


# -------------------
# レア玉抽選
# -------------------

def roll_ball():

    r = random.random()

    if r < 0.80:
        return "⚪", 1

    elif r < 0.92:
        return "🔵", 2

    elif r < 0.98:
        return "🟣", 5

    else:
        return "🟡", 20


# -------------------
# シンボル抽選
# -------------------

def roll_symbol():

    if st.session_state.chance_spins > 0:

        return random.choices(
            SYMBOLS,
            weights=[10, 10, 15, 20, 45]
        )[0]

    return random.choice(SYMBOLS)


# -------------------
# 実績解除
# -------------------

def unlock(title):

    if title not in st.session_state.achievements:

        st.session_state.achievements.append(title)
        st.toast(f"🏆 実績解除: {title}")


# -------------------
# 発射処理
# -------------------

def fire_ball():

    ball, multiplier = roll_ball()

    symbol = roll_symbol()

    st.session_state.reels.append(
        {
            "symbol": symbol,
            "multiplier": multiplier,
            "ball": ball
        }
    )

    if len(st.session_state.reels) > 3:
        st.session_state.reels.pop(0)

    st.session_state.exp += 10

    # LVUP

    need_exp = st.session_state.level * 100

    if st.session_state.exp >= need_exp:

        st.session_state.exp -= need_exp
        st.session_state.level += 1

        st.toast(
            f"🔥 LEVEL UP Lv.{st.session_state.level}"
        )

    # 実績

    if ball == "🟡":
        unlock("金玉初出現")

    if st.session_state.level >= 10:
        unlock("Lv10到達")

    # スロット判定

    if len(st.session_state.reels) == 3:

        a = st.session_state.reels[0]
        b = st.session_state.reels[1]
        c = st.session_state.reels[2]

        if (
            a["symbol"] ==
            b["symbol"] ==
            c["symbol"]
        ):

            symbol = a["symbol"]

            reward = (
                BASE_REWARDS[symbol]
                *
                a["multiplier"]
                *
                b["multiplier"]
                *
                c["multiplier"]
            )

            st.session_state.money += reward

            st.session_state.combo += 1

            # コンボボーナス

            if st.session_state.combo >= 5:

                combo_bonus = reward * 10

                st.session_state.money += combo_bonus

                st.success(
                    f"🔥 COMBO x5! +{combo_bonus}"
                )

                st.session_state.combo = 0

            # 7揃い

            if symbol == "7️⃣":

                st.session_state.jackpot += 1
                st.session_state.chance_spins = 30

                st.balloons()

                unlock("初ジャックポット")

            else:

                st.snow()

            st.success(
                f"{symbol}{symbol}{symbol}"
                f" +{reward}"
            )

        else:

            st.session_state.combo = 0

    # 確変消費

    if st.session_state.chance_spins > 0:

        st.session_state.chance_spins -= 1


# -------------------
# UI
# -------------------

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

# EXP

need_exp = st.session_state.level * 100

progress = min(
    st.session_state.exp / need_exp,
    1.0
)

st.write(
    f"EXP : "
    f"{st.session_state.exp}/{need_exp}"
)

st.progress(progress)

# 確変

if st.session_state.chance_spins > 0:

    st.warning(
        f"🔥 確変中 "
        f"{st.session_state.chance_spins}回"
    )

st.divider()

# 発射

col1, col2 = st.columns(2)

with col1:

    if st.button(
        "🎱 発射",
        use_container_width=True
    ):
        fire_ball()

with col2:

    auto = st.toggle(
        "🤖 オート発射",
        value=st.session_state.auto_fire,
        disabled=(
            st.session_state.level < 10
        )
    )

    st.session_state.auto_fire = auto

    if st.session_state.level < 10:
        st.caption("Lv10で解放")

# スロット表示

st.subheader("🎰 SLOT")

cols = st.columns(3)

for i in range(3):

    with cols[i]:

        if i < len(st.session_state.reels):

            reel = st.session_state.reels[i]

            st.markdown(
                f"""
                <h1 style="text-align:center">
                {reel['ball']}
                <br>
                {reel['symbol']}
                </h1>
                """,
                unsafe_allow_html=True
            )

        else:

            st.markdown(
                "<h1 style='text-align:center'>❓</h1>",
                unsafe_allow_html=True
            )

# 実績

st.divider()

st.subheader("🏆 Achievements")

if st.session_state.achievements:

    for a in st.session_state.achievements:
        st.success(a)

else:

    st.info("まだありません")

# リセット

st.divider()

if st.button("🔄 リセット"):

    for k in list(defaults.keys()):
        st.session_state[k] = defaults[k]

    st.rerun()

# -------------------
# オート発射
# -------------------

if (
    st.session_state.auto_fire
    and
    st.session_state.level >= 10
):

    time.sleep(0.5)

    fire_ball()

    st.rerun()
