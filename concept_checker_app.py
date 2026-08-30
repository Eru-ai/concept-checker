"""
NCEA Concept Checker — "Explain It Back"
Tests whether YOU actually understand a topic, not the other way around.

Flow:
1. You pick a subject + topic
2. AI gives you a concept to explain
3. You explain it in your own words
4. AI tells you what's right, what's missing, what's confused

Run with: streamlit run concept_checker_app.py
"""

import os
import google.generativeai as genai
from dotenv import load_dotenv
import streamlit as st

# --- Config ---
MODEL_NAME = "gemini-2.5-flash-lite"

# --- Page setup ---
st.set_page_config(
    page_title="Concept Checker",
    page_icon="🧠",
    layout="wide",
)

# --- Title and description ---
st.title("🧠 Concept Checker")
st.markdown(
    "**Don't just read notes. Explain them back.** "
    "Pick a topic, get a concept to explain in your own words, then find out exactly where your understanding is solid vs shaky."
)

with st.expander("ℹ️  How this works (and why it's different)"):
    st.markdown(
        """
**Most study tools push info AT you.** This one makes you produce it.

**Why that matters:** if you can't explain something clearly, you don't actually understand it. Re-reading notes gives you a false sense of mastery. Explaining out loud (or in writing) exposes the gaps.

**Steps:**
1. **Pick a subject and topic** (e.g., NCEA Level 2 Maths — Differentiation)
2. (Optional) Pick a difficulty level
3. Hit **Get a concept to explain** — AI gives you something specific
4. Type your explanation in your own words (don't look it up)
5. Hit **Check my understanding** — AI tells you:
   - What you got right
   - What's missing
   - What's confused or wrong
   - A clear correct explanation you can compare to

**Use it before any test.** Solid concepts feel fast. Shaky ones become obvious.

Tick **Explain in simpler English** if English isn't your first language.

**Remember:** AI can make mistakes. This feedback is a guide, not an official grade — check anything important with your teacher.
"""
    )

# --- API key check ---
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    st.error("No GEMINI_API_KEY found. Set it in your .env file or Streamlit secrets.")
    st.stop()
genai.configure(api_key=api_key)


# --- Session state for keeping the concept across reruns ---
if "current_concept" not in st.session_state:
    st.session_state.current_concept = ""

# --- Inputs ---
col1, col2 = st.columns(2)
with col1:
    subject = st.text_input(
        "Subject",
        placeholder="e.g. NCEA Level 2 Maths, NCEA Level 2 Physics, NCEA Level 2 English...",
    )
with col2:
    topic = st.text_input(
        "Topic",
        placeholder="e.g. Differentiation, Projectile motion, Literary devices...",
    )

difficulty = st.select_slider(
    "Difficulty",
    options=["Easy", "Medium", "Hard", "Excellence-level"],
    value="Medium",
)

# --- Simpler English (ESL) toggle — visible so students who need it can find it ---
simpler_english = st.checkbox("🌏 Explain in simpler English (for English as a second language)")

# ESL instruction — simplify the LANGUAGE of the feedback, never the marking
esl = (
    "\nLANGUAGE: Write for a student who is still learning English. "
    "Use very simple English, like you are explaining to someone new to the language. "
    "Rules: keep sentences short (about 10 words or less). "
    "Use easy, common words. Avoid idioms, slang, and long words where a short word works. "
    "Explain every technical term in plain words the first time you use it. "
    "Keep all the subject content and marking fully correct — make the WORDS simpler, not the standard.\n"
    if simpler_english else ""
)

# --- Step 1: Get a concept ---
if st.button("🎯 Get a concept to explain", type="secondary", use_container_width=True):
    if not subject.strip() or not topic.strip():
        st.warning("Please fill in both Subject and Topic first.")
    else:
        concept_prompt = f"""You are an experienced NCEA teacher in New Zealand.

A student is studying for a test on:
- Subject: {subject}
- Topic: {topic}
- Difficulty: {difficulty}

Generate ONE specific concept, idea, or relationship within this topic that the student should be able to explain in their own words.

RULES:
- The concept should be ONE thing — not a whole topic.
- It should be the kind of question a teacher might ask to test whether the student really *understands* the topic, not just memorises it.
- Difficulty calibrated: Easy = surface understanding, Medium = standard NCEA Achieved/Merit, Hard = Merit/Excellence, Excellence-level = deep connections and reasoning.
- Be specific. Bad example: "Explain differentiation." Good example: "Explain why the derivative of sin(x) is cos(x), and what this tells us about the rate of change of sine."
{esl}
Respond with JUST the concept/question, no introduction or framing. One or two sentences."""

        with st.spinner("Getting a concept for you..."):
            model = genai.GenerativeModel(MODEL_NAME)
            response = model.generate_content(concept_prompt)
            st.session_state.current_concept = response.text.strip()

# --- Show concept + explanation input ---
if st.session_state.current_concept:
    st.divider()
    st.markdown("### 🎯 Concept to explain")
    st.info(st.session_state.current_concept)

    explanation = st.text_area(
        "Your explanation (in your own words — don't look it up)",
        height=200,
        placeholder="Type or paste your explanation here. Be honest — guessing is part of the learning.",
    )

    # --- Step 2: Check understanding ---
    if st.button("✅ Check my understanding", type="primary", use_container_width=True):
        if not explanation.strip():
            st.warning("Type your explanation first.")
        else:
            check_prompt = f"""You are an experienced NCEA teacher in New Zealand reviewing a student's explanation of a concept.

CONTEXT:
- Subject: {subject}
- Topic: {topic}
- Difficulty: {difficulty}

CONCEPT THE STUDENT WAS ASKED TO EXPLAIN:
{st.session_state.current_concept}

THE STUDENT'S EXPLANATION:
{explanation}

Your job: identify exactly what the student does and doesn't understand. Be honest, specific, and constructive. Refer to the student as "you".

Your response must have EXACTLY these four sections, in this order, using these exact headers:

## ✅ What you got right
- Specific parts that show real understanding. Quote phrases from their explanation where helpful.
- If genuinely nothing was right, say so honestly (in a constructive way).

## ⚠️ What's missing
- Specific concepts, links, or details that should have been in the explanation but weren't.
- For each, briefly state why it matters.

## ❌ What's confused or wrong
- Specific misconceptions or errors. Quote the student's phrasing.
- For each, explain WHY it's wrong (not just that it is).

## 📘 The clear explanation
- A correct explanation at the length a strong student would ACTUALLY write in a test — not longer.
- Aim for 3–5 short numbered points, one idea each. Concise, not exhaustive.
- Build from the simplest idea up to the full concept.
- Use plain text math notation (sin(x), x^2, sqrt(2), θ, Δ, π) — no LaTeX.

GUIDELINES:
- Be honest. Sugar-coating a weak explanation doesn't help.
- Be specific. "You need more detail" is useless. "You didn't mention what 'rate of change' means in this context" is useful.
- The goal is for the student to see exactly where their thinking is solid vs shaky.
{esl}"""

            with st.spinner("Checking your understanding..."):
                model = genai.GenerativeModel(MODEL_NAME)
                response = model.generate_content(check_prompt)

            st.divider()
            st.markdown(response.text)
            # --- Trust signal: always-on reminder under every result ---
            st.caption("⚠️ AI can make mistakes. This is a guide, not an official grade — check important things with your teacher.")

            st.download_button(
                label="📥 Download feedback as .txt",
                data=response.text,
                file_name="concept_check.txt",
                mime="text/plain",
            )

st.divider()
st.caption("Found a bug or have feedback? Email me: your@email.com")