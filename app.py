import streamlit as st
from pathlib import Path
from io import StringIO
import pandas as pd

# --- PAGE CONFIG ---
st.set_page_config(page_title="Plan Smart", layout="wide")

# --- CUSTOM CSS FOR STYLING ---
st.markdown("""
<style>
.progress-container {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 1rem;
}
.progress-step {
    flex: 1;
    text-align: center;
    position: relative;
    font-weight: 500;
}
.progress-step::before {
    content: '';
    position: absolute;
    top: 50%;
    left: 0;
    width: 100%;
    height: 4px;
    background-color: #ccc;
    z-index: -1;
}
.progress-step.active::before {
    background-color: #4CAF50;
}
.progress-label {
    background-color: white;
    padding: 4px 10px;
    border-radius: 8px;
}
.chat-box {
    background-color: #f5f5f5;
    border-radius: 10px;
    padding: 1rem;
    height: 300px;
    overflow-y: auto;
    border: 1px solid #ddd;
}
.result-box {
    background-color: #fafafa;
    border-radius: 10px;
    padding: 1rem;
    min-height: 200px;
    border: 1px solid #ddd;
}
.file-icon {
    font-size: 24px;
}
</style>
""", unsafe_allow_html=True)

# --- PROGRESS BAR WITH STEPS ---

if 'current_step' not in st.session_state:
    st.session_state['current_step'] = 0
number_of_all_steps = 5

my_bar = st.empty()

# --- MAIN LAYOUT ---
top_col1, top_col2 = st.columns([8, 2])

# LEFT: CHAT / INSTRUCTIONS BOX
with top_col1:
    st.subheader("Instructions")

    chat_messages = [
        "👋 Welcome to the Estimation Assistant!",
        "📂 Please upload your room documents on the right.",
        "🧮 I will estimate room values and calculate costs for you.",
        "📊 When ready, click 'Generate Report' below.",
        "📊 When ready, click 'Generate Report' below."
    ]
    st.markdown(chat_messages[st.session_state['current_step']])
    
    st.markdown('</div>', unsafe_allow_html=True)

# RIGHT: FILE UPLOAD + ICON OVERVIEW
with top_col2:
    st.subheader("Upload Documents")
    uploaded_files = st.file_uploader("Upload files", accept_multiple_files=True)

    if uploaded_files:
        st.session_state['current_step'] = st.session_state['current_step'] +1
        st.markdown(f"Files included")
# --- LOWER SECTION: RESULTS + REPORT BUTTON ---
bottom_col1, bottom_col2 = st.columns([8,2])

with bottom_col1:
    st.subheader("Results")
    
    result_box = st.empty()

with result_box.container():
    # st.markdown('<div class="result-box">', unsafe_allow_html=True)
    st.write("✅ Analysis complete! Here are your results:")
    st.table({"Room": ["A", "B", "C"], "Value": [1200, 980, 1450]})
    st.markdown('</div>', unsafe_allow_html=True)

with bottom_col2:
    st.subheader("Report Generation")
    if st.button("📘 Generate Report", use_container_width=True):
        st.success("Report generation started...")
    st.markdown('</div>', unsafe_allow_html=True)

# Progressbar
with my_bar:
    match st.session_state['current_step']:
        case 0: st.progress(1, text="Start")
        case 1: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Room Assignment")
        case 2: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Value Estimation")
        case 3: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Cost Estimation")
        case 4: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Report")
