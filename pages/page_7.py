import streamlit as st
from pathlib import Path
from io import StringIO
import pandas as pd
import os
from ui_functions import styling, process_file, display_progressbar,display_message, generateTemplateButton
from cost_estimation import measures
# --- PAGE CONFIG ---
st.set_page_config(page_title="Plan Smart", layout="wide")

styling()


# --- PROGRESS BAR WITH STEPS ---

my_bar = st.empty()

# --- MAIN LAYOUT ---
top_col1, top_col2, top_col3 = st.columns([2, 5, 3])

# LEFT: CHAT / INSTRUCTIONS BOX
# The messages can be implemented in ui_functions
with top_col1:
    st.subheader("Instructions")
    display_message()
    
    st.markdown('</div>', unsafe_allow_html=True)

# RIGHT: FILE UPLOAD + ICON OVERVIEW

with top_col2:
    st.subheader("Heating types")

with top_col3 : 
    st.subheader("Heating source")
    heat_src = st.selectbox("Select main heating source", options=["Wärmepumpe", "Fernwärmeübergabekompensator"])
# --- LOWER SECTION: RESULTS + REPORT BUTTON ---
bottom_col1, bottom_col2 = st.columns([8,2])
    # ...existing code...
with bottom_col1:
    # Your data
    values = [i for i in range(1, 20)]
    options = measures.keys()
    if heat_src == "Fernwärmeübergabekompensator":
        default_val = "Heizkörper"
    else:
        default_val = "Fußbodenheizung"
    # Create DataFrame
    df = pd.DataFrame({
        "Item": values,
        "Category": [default_val] * len(values)  # Use None instead of empty string
    })
    # Initialize session state
    if 'saved_data' not in st.session_state:
        st.session_state.saved_data = pd.DataFrame({
            "Item": values,
            "Category": [None] * len(values)
        })

    if 'previous_data' not in st.session_state:
        st.session_state.previous_data = st.session_state.saved_data.copy()

    # Configure the data editor
    st.subheader("Select categories for each item:")
    edited_df = st.data_editor(
        df,
        column_config={
            "Item": st.column_config.TextColumn(
                "Item Name",
                width="medium",
                disabled=True
            ),
            "Category": st.column_config.SelectboxColumn(
                "Category",
                width="medium",
                options=options,
                required=False
            )
        },
        hide_index=True,
        use_container_width=True,
        num_rows="fixed"
    )
    # Function to save data
    def save_data(current_df):
        st.session_state.saved_data = current_df.copy()
        st.session_state.previous_data = current_df.copy()
        st.success("Data saved successfully!")

    # Check if data has changed and save
    if not edited_df.equals(st.session_state.previous_data):
        save_data(edited_df)
with bottom_col2:
    generateTemplateButton()
    st.markdown('</div>', unsafe_allow_html=True)

# Progressbar
with my_bar:
    display_progressbar()
