import streamlit as st
import random

st.set_page_config(
    page_title="Pachi Slot Rush",
    layout="wide"
)

SYMBOLS = [
    "🍒",
    "🍋",
    "🔔",
    "⭐",
    "7️⃣"
]

REWARDS = {
    "🍒":100,
    "🍋":150,
    "🔔":300,
    "⭐":1000,
    "7️⃣":10000
}

if "money" not in st.session_state:
    st.session_state.money = 1000

if "reels" not in st.session_state:
    st.session_state.reels = []

if "jackpot" not in st.session_state:
    st.session_state.jackpot = 0

st.title("🎰 Pachi Slot Rush")

st.metric(
    "所持コイン",
    st.session_state.money
)

st.metric(
    "ジャックポット回数",
    st.session_state.jackpot
)

st.divider()

col1,col2,col3 = st.columns([1,2,1])

with col2:

    st.subheader("🎱 ボール発射")

    if st.button(
        "発射",
        use_container_width=True
    ):

        symbol = random.choice(SYMBOLS)

        st.session_state.reels.append(
            symbol
        )

        st.success(
            f"{symbol}獲得！"
        )

        if len(
            st.session_state.reels
        ) > 3:

            st.session_state.reels.pop(0)

st.divider()

slot1 = "❓"
slot2 = "❓"
slot3 = "❓"

if len(st.session_state.reels) >= 1:
    slot1 = st.session_state.reels[0]

if len(st.session_state.reels) >= 2:
    slot2 = st.session_state.reels[1]

if len(st.session_state.reels) >= 3:
    slot3 = st.session_state.reels[2]

c1,c2,c3 = st.columns(3)

with c1:
    st.markdown(
        f"<h1 style='text-align:center'>{slot1}</h1>",
        unsafe_allow_html=True
    )

with c2:
    st.markdown(
        f"<h1 style='text-align:center'>{slot2}</h1>",
        unsafe_allow_html=True
    )

with c3:
    st.markdown(
        f"<h1 style='text-align:center'>{slot3}</h1>",
        unsafe_allow_html=True
    )

st.divider()

if len(st.session_state.reels) == 3:

    a,b,c = st.session_state.reels

    if a == b == c:

        reward = REWARDS[a]

        st.balloons()

        st.session_state.money += reward

        if a == "7️⃣":
            st.session_state.jackpot += 1

        st.success(
            f"🎉 {a}{a}{a} 成立！ "
            f"+{reward}コイン"
        )

        st.session_state.reels = []

st.divider()

if st.button("リセット"):

    st.session_state.money = 1000
    st.session_state.reels = []
    st.session_state.jackpot = 0

    st.rerun()
