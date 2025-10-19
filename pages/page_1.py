import streamlit as st
from pathlib import Path
from io import StringIO
import pandas as pd
import os
from ui_functions import styling, process_file, display_progressbar,display_message, generateTemplateButton, generateBackButton, generateNextButton


styling()

my_bar = st.empty()
st.session_state['current_step'] = 1

# --- MAIN LAYOUT ---
top_col1, top_col2 = st.columns([3, 7])


# LEFT: CHAT / INSTRUCTIONS BOX
with top_col1:
    display_message()
    
    st.markdown('</div>', unsafe_allow_html=True)

# RIGHT: FILE UPLOAD + ICON OVERVIEW
with top_col2:
    st.subheader("Raumdaten-Dokument hochladen")
    uploaded_roomlist = st.file_uploader(" ", accept_multiple_files=False)
    uploaded = process_file(uploaded_roomlist)
    if uploaded:
        st.session_state['current_step'] += 1
        st.switch_page(f"pages/page_{st.session_state['current_step']}.py")

# --- LOWER SECTION: RESULTS + REPORT BUTTON ---
bottom_col1, bottom_col2 = st.columns([8,2])


# Progressbar
with my_bar:
    display_progressbar()