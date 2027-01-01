import streamlit as st

import memory
from agent import run_agent
from tools import COURSES, calculate_required_gpa, degree_progress, to_codes
import pandas as pd

st.set_page_config(page_title="AI Academic Advisor", page_icon="🎓")
st.title("🎓 AI Academic Advisor")
st.caption("Your personal AI-powered academic assistant")

student_id = st.sidebar.text_input("Your roll number", "demo-student").strip()
if not student_id:
    st.info("Enter your roll number in the sidebar to start.")
    st.stop()

if st.session_state.get("student_id") != student_id:
    st.session_state.student_id = student_id
    st.session_state.history = []

for message in st.session_state.history:
    st.chat_message(message["role"]).write(message["content"])

# Quick question buttons
examples = {
    "📚 Next courses": "Which courses should I take next semester?",
    "🎯 Target GPA": "What GPA do I need next semester to reach my target CGPA?",
    "🎓 Degree progress": "How far am I from completing my degree?",
    "📖 Attendance rule": "What is the attendance rule?",
}
clicked = None
for column, (label, text) in zip(st.columns(len(examples)), examples.items()):
    if column.button(label):
        clicked = text

typed = st.chat_input("Ask about courses, GPA or university rules...")
question = typed or clicked

if question:
    st.chat_message("user").write(question)
    try:
        with st.spinner("Thinking..."):
            answer, steps = run_agent(question, st.session_state.history, student_id)
    except Exception as e:
        if "rate_limit" in str(e):
            st.warning("Too many requests. Please wait one minute and try again.")
        else:
            st.error(f"Something went wrong: {e}")
    else:
        with st.chat_message("assistant"):
            with st.expander(f"Agent steps ({len(steps)})"):
                for i, step in enumerate(steps, 1):
                    st.write(f"Step {i}: {step['tool']}")
                    st.json({"input": step["input"], "output": step["output"]})
            st.write(answer)
        st.session_state.history.extend([
            {"role": "user", "content": question},
            {"role": "assistant", "content": answer},
        ])

# Sidebar (drawn last so it shows the newest saved data)
profile = memory.load_profile(student_id)
version = f"{student_id}-{profile}"  # refreshes the boxes when the profile changes


def saved(name, high):
    return float(min(max(profile.get(name) or 0, 0), high))


with st.sidebar:
    codes = pd.read_csv(COURSES)["code"].tolist()
    with st.form("profile_form"):
        st.subheader("My profile")
        cgpa = st.number_input("Current CGPA", 0.0, 4.0, saved("current_cgpa", 4), key=f"c{version}")
        credits = st.number_input("Completed credit hours", 0.0, 200.0, saved("completed_credits", 200), 1.0, key=f"h{version}")
        target = st.number_input("Target CGPA", 0.0, 4.0, saved("target_cgpa", 4), key=f"t{version}")
        done = st.multiselect(
            "Passed courses", codes,
            [c for c in to_codes(profile.get("completed_courses") or []) if c in codes],
            key=f"d{version}",
        )
        goal = st.text_input("Career goal", profile.get("career_goal") or "", key=f"g{version}")
        if st.form_submit_button("Save profile"):
            data = {"completed_courses": done, "career_goal": goal}
            numbers = {"current_cgpa": cgpa, "completed_credits": credits, "target_cgpa": target}
            data.update({k: v for k, v in numbers.items() if v > 0})
            memory.save_profile(student_id, data)
            st.rerun()

    if credits:
        info = degree_progress(credits)
        st.progress(min(credits / 130, 1.0), text=f"{info['remaining_credits']:g} credit hours left")

    if cgpa and credits and target:
        with st.expander("Quick GPA calculator"):
            next_credits = st.number_input("Next semester credits", 1, 21, 15)
            result = calculate_required_gpa(cgpa, credits, target, next_credits)
            if result["achievable"]:
                st.success(f"You need a GPA of {result['required_gpa']}")
            else:
                st.error(f"Not possible in one semester. Best CGPA: {result['best_possible_cgpa']}")

    if st.session_state.history:
        chat = "\n\n".join(f"{m['role'].upper()}: {m['content']}" for m in st.session_state.history)
        st.download_button("Download chat", chat, "advice.txt")
        if st.button("Clear chat"):
            st.session_state.history = []
            st.rerun()
