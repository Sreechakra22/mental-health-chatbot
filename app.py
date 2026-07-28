import streamlit as st
import pandas as pd
import random
import datetime
import time
import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer

st.set_page_config(
    page_title="Mental Health Companion",
    page_icon="🫂",
    layout="centered",
    initial_sidebar_state="expanded",
)

@st.cache_resource
def load_sentiment_analyzer():
    try:
        return SentimentIntensityAnalyzer()
    except Exception:
        nltk.download("vader_lexicon", quiet=True)
        return SentimentIntensityAnalyzer()

sid = load_sentiment_analyzer()

POSITIVE_RESPONSES = [
    "That's wonderful to hear — keep noticing what helps you feel good. 🌟",
    "Great! It's lovely that you're feeling positive. Celebrate that. 🎉",
    "Nice — small wins are important. Keep going! 💪",
    "You're doing amazing, even if it doesn't always feel like it. 💖",
    "Keep that positive energy going — small steps lead to big growth! 🚀",
]

NEUTRAL_RESPONSES = [
    "Thanks for sharing. It's okay to have quieter or in-between days. 🧡",
    "Neutral days are part of the journey. Just showing up is powerful. ✨",
    "I hear you — steady moments help us rest and reset. 🌿",
]

NEGATIVE_RESPONSES = [
    "That sounds really tough. Remember, it's okay to feel this way, and I'm here for you. 💙",
    "Your feelings are completely valid, and it took courage to share that. 🤝",
    "I'm sorry you're hurting. We can take this one small step at a time. 💬",
    "It takes real strength to reach out when things are hard. I'm proud of you for showing up. 💫",
]

RELAXATION_TIPS = [
    "Try 5 minutes of slow, deep breathing: inhale for 4, hold 4, exhale 6.",
    "Write down 3 things you're grateful for, even small ones.",
    "Take a short walk and focus on what you see, hear, and feel.",
    "Listen to calming music or ambient sounds for a few minutes.",
    "Try progressive muscle relaxation: tense and relax each muscle slowly.",
]

CRISIS_KEYWORDS = [
    "suicide", "kill myself", "end my life", "i want to die",
    "i'll die", "hurting myself", "self harm", "self-harm", "die by suicide"
]

CRISIS_MESSAGE = (
    "🚨 I'm really concerned by what you've shared. "
    "If you're in immediate danger or thinking about hurting yourself, "
    "please contact local emergency services (911 in the US, 112 in many countries) "
    "or reach out to someone you trust.\n\n"
    "You matter and help is available. 💙"
)

def analyze_sentiment(text: str):
    scores = sid.polarity_scores(text)
    compound = scores["compound"]
    if compound >= 0.05:
        return "positive", scores
    elif compound <= -0.05:
        return "negative", scores
    else:
        return "neutral", scores

def detect_crisis(text: str) -> bool:
    lower = text.lower()
    return any(kw in lower for kw in CRISIS_KEYWORDS)

def generate_response(sentiment: str) -> str:
    if sentiment == "positive":
        return random.choice(POSITIVE_RESPONSES)
    elif sentiment == "neutral":
        return random.choice(NEUTRAL_RESPONSES)
    else:
        tip = random.choice(RELAXATION_TIPS)
        return f"{random.choice(NEGATIVE_RESPONSES)}\n\n🪄 *Tip:* {tip}"

def history_to_dataframe(history):
    df = pd.DataFrame(history)
    if not df.empty:
        df = df[["time", "role", "text", "meta"]].fillna("")
    return df

if "history" not in st.session_state:
    st.session_state.history = []
if "negative_streak" not in st.session_state:
    st.session_state.negative_streak = 0
if "current_page" not in st.session_state:
    st.session_state.current_page = "🏠 Home"
if "is_breathing" not in st.session_state:
    st.session_state.is_breathing = False

st.sidebar.title("🫂 Mental Health Companion")

page = st.sidebar.radio(
    "Navigate to:",
    ["🏠 Home", "💬 Chat", "🌿 Relaxation", "📚 Resources", "ℹ️ About"],
    index=["🏠 Home", "💬 Chat", "🌿 Relaxation", "📚 Resources", "ℹ️ About"].index(st.session_state.current_page)
)
st.session_state.current_page = page

def append_message(role: str, text: str, meta: str = ""):
    st.session_state.history.append({
        "role": role,
        "text": text,
        "time": datetime.datetime.utcnow().isoformat(),
        "meta": meta
    })

def stop_breathing_session():
    st.session_state.is_breathing = False

if page == "🏠 Home":
    st.title("🫂 Mental Health Companion")
    st.markdown(
        """
        Welcome to your safe space 💖
        This chatbot offers **empathetic, motivational support**,
        **relaxation tips**, and **guided breathing** to help manage stress.
        """
    )
    st.markdown("### 🌟 How to use")
    st.markdown(
        """
        1. Go to **💬 Chat** and type how you're feeling.
        2. The bot analyzes your mood and responds kindly.
        3. Visit **🌿 Relaxation** for calming exercises.
        4. Check **📚 Resources** for helpful info and download chat history.
        """
    )

    def switch_to_chat():
        st.session_state.current_page = "💬 Chat"
        st.rerun()

    if st.button("🚀 Start Chatting", on_click=switch_to_chat):
        pass

elif page == "💬 Chat":
    st.header("💬 Chat — How are you feeling?")
    st.markdown("_Your messages stay private to your browser session._")

    for msg in st.session_state.history:
        with st.chat_message(msg["role"]):
            st.write(msg["text"])
            if msg.get("meta"):
                st.caption(msg["meta"])

    try:
        user_input = st.chat_input("Type your feelings here...")
    except Exception:
        user_input = st.text_input("Type your feelings here...")

    if user_input:
        append_message("user", user_input)
        sentiment, scores = analyze_sentiment(user_input)

        if detect_crisis(user_input):
            append_message("assistant", CRISIS_MESSAGE, meta="⚠️ CRISIS DETECTED")
            st.rerun()
        else:
            bot_response = generate_response(sentiment)
            append_message("assistant", bot_response, meta=f"Sentiment: {sentiment} (score {scores['compound']:.2f})")

            if sentiment == "negative":
                st.session_state.negative_streak += 1
            else:
                st.session_state.negative_streak = 0

            if st.session_state.negative_streak >= 3:
                extra_msg = (
                    "I’ve noticed a few tough messages in a row. "
                    "You matter, and reaching out to a professional or trusted person can help. 💙"
                )
                append_message("assistant", extra_msg, meta="Support Suggestion")

            st.rerun()

    st.markdown("---")
    df = history_to_dataframe(st.session_state.history)
    if not df.empty:
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button("📥 Download Chat History", csv_bytes, "chat_history.csv", "text/csv")
    else:
        st.info("No conversation yet. Start chatting above!")

elif page == "🌿 Relaxation":
    st.header("🌿 Guided Breathing Exercise")
    st.markdown("A few deep breaths can calm your nervous system and clear your mind.")

    cycles = st.slider("🧘 Number of breathing cycles", 1, 6, 4)
    seconds = st.slider("⏳ Seconds per step", 3, 6, 4)
    
    control_col, status_col = st.columns([1, 2])
    
    if not st.session_state.is_breathing:
        if control_col.button("Start Breathing 🌬️", use_container_width=True):
            st.session_state.is_breathing = True
            st.rerun() 
        status_col.info("Ready to begin.")
    else:
        control_col.button("Stop Breathing 🛑", use_container_width=True, on_click=stop_breathing_session)
        status_col.warning("In progress... (Click Stop to interrupt after the current step.)")
        
        placeholder = st.empty()
        try:
            for i in range(cycles):
                if not st.session_state.is_breathing:
                    break

                placeholder.markdown(f"### Cycle {i+1}/{cycles} — Inhale ⬆️ ({seconds}s)")
                time.sleep(seconds)
                if not st.session_state.is_breathing: break

                placeholder.markdown(f"### Cycle {i+1}/{cycles} — Hold ✋ ({seconds}s)")
                time.sleep(seconds)
                if not st.session_state.is_breathing: break

                placeholder.markdown(f"### Cycle {i+1}/{cycles} — Exhale ⬇️ ({seconds}s)")
                time.sleep(seconds)
                if not st.session_state.is_breathing: break
                
                placeholder.markdown(f"### Cycle {i+1}/{cycles} — Pause ⏸️ ({seconds}s)")
                time.sleep(seconds)
            
            if st.session_state.is_breathing:
                placeholder.markdown("✅ Great job! Notice how your body feels now. 🫧")
            else:
                placeholder.markdown("❌ Exercise stopped. Try again when you're ready. 🧘")

        except Exception:
            st.warning("Exercise interrupted. Try again with fewer cycles if needed.")
        finally:
            st.session_state.is_breathing = False
            st.rerun()

    st.markdown("---")
    st.subheader("🪄 More Relaxation Tips")
    for t in RELAXATION_TIPS:
        st.write("•", t)

elif page == "📚 Resources":
    st.header("📚 Resources & Support")
    st.markdown(
        """
        If you're feeling distressed:
        - 💬 Talk to a trusted friend, family member, or counselor.
        - 🚨 If in immediate danger, call local emergency services.
        - 🌐 Check international helplines like Befrienders Worldwide.
        """
    )
    st.subheader("🧰 Practical Tips")
    st.write(
        """
        • Break tasks into small steps.
        • Keep a ‘worry notebook’.
        • Rest, hydrate, and move your body gently.
        """
    )

    df = history_to_dataframe(st.session_state.history)
    if not df.empty:
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button("📥 Download Chat History", csv_bytes, "chat_history.csv", "text/csv")
    else:
        st.info("No conversation yet to download.")

elif page == "ℹ️ About":
    st.header("ℹ️ About This Project")
    st.markdown(
        """
        This Mental Health Companion Chatbot was built with **Streamlit**
        to support students' emotional well-being through **empathetic conversation**,
        **motivational messages**, and **relaxation tools**.

        ⚠️ This is **not a medical or crisis service**.
        If you need urgent help, contact emergency services or a trusted professional.
        """
    )
    st.subheader("🧑‍💻 Tech Info")
    st.write("- Built with Python + Streamlit")
    st.write("- Sentiment Analysis: NLTK VADER")
    st.write("- Local session-based chat history (no external storage)")
    st.write("- Downloadable chat transcripts")

st.markdown("---")
st.caption("🫂 Built as a supportive companion — not a replacement for professional care.")
