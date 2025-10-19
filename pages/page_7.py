import streamlit as st
from pathlib import Path
from io import StringIO
import pandas as pd
import os
from ui_functions import styling, display_progressbar,display_message, generateTemplateButton, generateButtons
from cost_estimation import measures
# --- PAGE CONFIG ---
st.set_page_config(page_title="Plan Smart", layout="wide")

styling()


# --- PROGRESS BAR WITH STEPS ---

my_bar = st.empty()
st.session_state['current_step'] = 7

# --- MAIN LAYOUT ---
top_col1, top_col2, top_col3 = st.columns([2, 5, 3])

# LEFT: CHAT / INSTRUCTIONS BOX
# The messages can be implemented in ui_functions
with top_col1:
    display_message()
    
    st.markdown('</div>', unsafe_allow_html=True)


with top_col3 : 
    st.subheader("Heizungsquelle")
    heat_src = st.selectbox("Wählen Sie ihre Hauptheizquelle", options=["Wärmepumpe", "Fernwärmeübergabekompensator"])
# --- LOWER SECTION: RESULTS + REPORT BUTTON ---
bottom_col1, bottom_col2 = st.columns([8,2])
    # ...existing code...
with bottom_col1:
    # Your data
    values = st.session_state['matched_results']['Matched Room Type'].unique().tolist()
    values = [v for v in values if pd.notna(v) and str(v).strip() != ""]
    options = measures.keys()
    if heat_src == "Fernwärmeübergabekompensator":
        default_val = "Heizkörper"
    else:
        default_val = "Fußbodenheizung"
    # Initialize session state
    if 'saved_data' not in st.session_state:
        st.session_state.saved_data = pd.DataFrame({
            "Item": values,
            "Category": [None] * len(values)
        })
    # Create a mapping dictionary from room type number to description
    roomtype_df = st.session_state['roomtype']
    # Try to find the correct column names
    number_col = None
    desc_col = None
    for col in roomtype_df.columns:
        col_lower = col.lower()
        if 'number' in col_lower or col == 'Number':
            number_col = col
        if 'description' in col_lower or 'desc' in col_lower or col == 'Description':
            desc_col = col

    if number_col and desc_col:
        # Convert Number column to string for consistent matching
        roomtype_mapping = dict(zip(
            roomtype_df[number_col].astype(str),
            roomtype_df[desc_col].astype(str)
    ))
    # Configure the data editor
    st.subheader("Wählen sie die Heizungskategorie für jeden Raum:")
    # Create DataFrame
    default_mask = {item: default_val for item in values}
    default_mask["5"] = "Heizkörper"  # setting a different default WC's
    df = pd.DataFrame({
        "Item": values,
        "Description": [roomtype_mapping.get(str(item), "") for item in values],
        "Category": [default_mask[val] for val in values]  # Use None instead of empty string
    })
    edited_df = st.data_editor(
        df,
        column_config={
            "Item": st.column_config.TextColumn(
                "Item Name",
                width="medium",
                disabled=True
            ),
            "Description": st.column_config.TextColumn(
                "Description",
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
        st.success("Daten erfolgreich gespeichert!")

    # Check if data has changed and save
    if not edited_df.equals(st.session_state.saved_data):
        save_data(edited_df)
with bottom_col2:
    generateTemplateButton()
    st.markdown('</div>', unsafe_allow_html=True)
    if st.button("💾 Save Changes", type="primary"):
        save_data(edited_df)
        st.success("Data saved successfully!")
    if st.download_button(
        label="📥 CSV herunterladen",
        data=st.session_state['saved_data'].to_csv(index=False).encode('utf-8'),
        file_name='matched_room_report.csv',
        mime='text/csv',
        use_container_width=True
    ):
        st.success("Report downloaded successfully!")



# --- NAVIGATION ---
if st.button("Next Step →", type="primary", use_container_width=True):
    st.session_state['current_step'] = st.session_state['current_step'] + 1
    st.success("Moving to next step...")
    # Navigate to next page when ready
    st.switch_page("pages/page_7_c.py")

# Progressbar
with my_bar:
    display_progressbar()
