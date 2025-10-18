import streamlit as st
from pathlib import Path
from io import StringIO
import pandas as pd
import os
from ui_functions import styling, process_file, display_progressbar,display_message

# --- PAGE CONFIG ---
st.set_page_config(page_title="Plan Smart", layout="wide")

styling()

# --- PROGRESS BAR WITH STEPS ---

if 'current_step' not in st.session_state:
    st.session_state['current_step'] = 0
if 'number_of_all_steps' not in st.session_state:
    st.session_state['number_of_all_steps'] = 5

my_bar = st.empty()

# --- MAIN LAYOUT ---
top_col1, top_col2 = st.columns([3, 7])

# LEFT: CHAT / INSTRUCTIONS BOX
with top_col1:
    st.subheader("Instructions")
    display_message()
    
    st.markdown('</div>', unsafe_allow_html=True)

# RIGHT: FILE UPLOAD + ICON OVERVIEW
with top_col2:
    st.subheader("Upload Documents")
    uploaded_roomlist = st.file_uploader("Upload roomlist", accept_multiple_files=False)
    print(uploaded_roomlist)
    uploaded = process_file(uploaded_roomlist)

    if uploaded:
        st.switch_page("pages/page_upload2.py")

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
    display_progressbar()