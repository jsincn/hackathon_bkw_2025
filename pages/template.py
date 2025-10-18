import streamlit as st
from pathlib import Path
from io import StringIO
import pandas as pd
import os
from ui_functions import styling, process_file, display_progressbar,display_message, generateTemplateButton

# --- PAGE CONFIG ---
st.set_page_config(page_title="Plan Smart", layout="wide")

styling()

# --- PROGRESS BAR WITH STEPS ---

my_bar = st.empty()

# --- MAIN LAYOUT ---
top_col1, top_col2 = st.columns([3, 7])

# LEFT: CHAT / INSTRUCTIONS BOX
# The messages can be implemented in ui_functions
with top_col1:
    st.subheader("Instructions")
    display_message()
    
    st.markdown('</div>', unsafe_allow_html=True)

# RIGHT: FILE UPLOAD + ICON OVERVIEW
with top_col2:
    st.subheader("Content")

# --- LOWER SECTION: RESULTS + REPORT BUTTON ---
bottom_col1, bottom_col2 = st.columns([8,2])

with bottom_col1:
    st.subheader("Content")
    
    result_box = st.empty()


with bottom_col2:
    generateTemplateButton()
    st.markdown('</div>', unsafe_allow_html=True)

# Progressbar
with my_bar:
    display_progressbar()