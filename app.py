import streamlit as st
from pathlib import Path
from io import StringIO
import pandas as pd
import os
from ui_functions import styling, process_file, display_progressbar,display_message

# --- PAGE CONFIG ---
st.set_page_config(page_title="Gebäude Planung", layout="wide")

styling()

# --- PROGRESS BAR WITH STEPS ---

if 'current_step' not in st.session_state:
    st.session_state['current_step'] = 1
if 'number_of_all_steps' not in st.session_state:
    st.session_state['number_of_all_steps'] = 10

    st.switch_page("pages/page_1.py")

