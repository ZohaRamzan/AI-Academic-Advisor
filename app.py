import streamlit as st
import memory
from agent import run_agent

st.set_page_config(
    page_title="AI Academic Advisor",
    page_icon="🎓"
)

st.title("🎓 AI Academic Advisor")
st.caption("Your personal AI-powered academic assistant")

student_id = st.sidebar.text_input(
    "Your roll number",
    "demo-student"
).strip()

if st.session_state.get("student_id") != student_id:
    st.session_state.student_id = student_id
    st.session_state.history = []

for message in st.session_state.history:
    st.chat_message(message["role"]).write(message["content"])

question = st.chat_input(
    "Ask about courses, GPA or university rules..."
)

if question:
    st.chat_message("user").write(question)

    try:
        with st.spinner("Thinking..."):
            answer, steps = run_agent(
                question,
                st.session_state.history,
                student_id
            )

    except Exception as e:
        st.error(f"Something went wrong: {e}")
        st.stop()

    with st.chat_message("assistant"):

        with st.expander(f"Agent steps ({len(steps)})"):
            for i, step in enumerate(steps, 1):
                st.write(f"Step {i}: {step['tool']}")
                st.json({
                    "input": step["input"],
                    "output": step["output"]
                })

        st.write(answer)

    st.session_state.history.extend([
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer}
    ])

st.sidebar.subheader("Saved memory")
st.sidebar.json(memory.load_profile(student_id))