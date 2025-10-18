import streamlit as st
from pathlib import Path
from io import StringIO
import pandas as pd
import os
from ui_functions import styling, process_file, display_progressbar,display_message, generateTemplateButton

# --- PAGE CONFIG ---
st.set_page_config(page_title="Plan Smart", layout="wide")

styling()

my_bar = st.empty()

# --- MAIN LAYOUT ---
top_col1, top_col2 = st.columns([3, 7])

print(f"pages/page_{st.session_state['current_step']}.py")

# LEFT: CHAT / INSTRUCTIONS BOX
with top_col1:
    st.subheader("Instructions")
    display_message()
    
    st.markdown('</div>', unsafe_allow_html=True)

# RIGHT: FILE UPLOAD + ICON OVERVIEW
with top_col2:
    st.subheader("Upload Documents")
    uploaded_roomlist = st.file_uploader("Upload roomlist", accept_multiple_files=False)
    uploaded = process_file(uploaded_roomlist)
    print(f"pages/page_{st.session_state['current_step']}.py - before uploaded")
    if uploaded:
        st.session_state['current_step'] += 1
        print(f"pages/page_{st.session_state['current_step']}.py")
        st.switch_page(f"pages/page_{st.session_state['current_step']}.py")

# --- LOWER SECTION: RESULTS + REPORT BUTTON ---
bottom_col1, bottom_col2 = st.columns([8,2])

with bottom_col1:
    st.subheader("Results")
    
    result_box = st.empty()


with bottom_col2:
    generateTemplateButton()

# Progressbar
with my_bar:
    display_progressbar()