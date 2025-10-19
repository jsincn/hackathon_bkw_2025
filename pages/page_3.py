import streamlit as st
from pathlib import Path
from io import StringIO
import pandas as pd
import os
from ui_functions import styling, display_progressbar, display_message

styling()
st.session_state['current_step'] = 3
# --- PROGRESS BAR WITH STEPS ---
my_bar = st.empty()

# --- MAIN LAYOUT ---
st.markdown("### Daten Vorschau")

# Check if data exists in session state
if 'roomlist' in st.session_state and 'roomtype' in st.session_state:
    # Side-by-side data display
    data_col1, data_col2 = st.columns(2)
    
    # LEFT COLUMN: Room List
    with data_col1:
        st.markdown("##### 📋 Raumdaten-Dokument")
        roomlist_df = st.session_state['roomlist']
        # Display dataframe
        st.dataframe(roomlist_df, use_container_width=True, height=400)
    
    # RIGHT COLUMN: Room Types
    with data_col2:
        st.markdown("##### 🏗️ Raumtypen-Dokument")
        roomtype_df = st.session_state['roomtype']
        # Display dataframe
        st.dataframe(roomtype_df, use_container_width=True, height=400)
else:
    st.warning("⚠️ Keine Daten gefunden. Bittl lade erst die Dokument hoch.")
    if st.button("← Zurück", use_container_width=True):
        st.switch_page("pages/page_2.py")

# --- LOWER SECTION: NAVIGATION ---
st.markdown("---")

bottom_col1, bottom_col2, bottom_col3 = st.columns([3, 4, 3])

with bottom_col2:
    if st.button("Weiter →", use_container_width=True, type="primary"):
        st.session_state['current_step'] = st.session_state.get('current_step', 0) + 1
        # Navigate to the loading page
        st.switch_page("pages/page_4.py")

# Progressbar
with my_bar:
    display_progressbar()