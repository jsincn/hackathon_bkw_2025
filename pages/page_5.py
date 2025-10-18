import streamlit as st
import pandas as pd
from io import BytesIO
from matching.matching_helper import perform_matching
from ui_functions import styling, display_progressbar

# --- PAGE CONFIG ---
st.set_page_config(page_title="Plan Smart - Matching Results", layout="wide")
styling()

# --- PROGRESS BAR ---
my_bar = st.empty()

# Check if matching has been done
if 'matched_results' not in st.session_state:
    st.error("⚠️ No matching results found. Please complete the matching process first.")
    if st.button("← Go Back"):
        st.switch_page("pages/page_upload2.py")
    st.stop()

# Get matched results
matched_df = st.session_state['matched_results'].copy()

# Add 'Original Index' column if it doesn't exist
if 'Original Index' not in matched_df.columns:
    matched_df['Original Index'] = matched_df.index
    st.session_state['matched_results'] = matched_df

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

    # Create a display version of Matched Room Type with format "number - description"
    def format_room_type(room_type_num):
        if pd.isna(room_type_num) or room_type_num == '' or room_type_num == 'None':
            return None
        room_type_str = str(room_type_num).strip()
        if room_type_str in roomtype_mapping:
            result = f"{room_type_str} - {roomtype_mapping[room_type_str]}"
            return result
        return room_type_str

    matched_df['Matched Room Type Display'] = matched_df['Matched Room Type'].apply(format_room_type)
else:
    st.error("Could not find Number or Description columns in roomtype data!")
    matched_df['Matched Room Type Display'] = matched_df['Matched Room Type']

# --- FILTER OPTIONS ---
filter_option = st.selectbox(
    "Filter by:",
    ["All", "Matched Only", "Unmatched Only", "Needs Review", "High Confidence"],
    key="filter_option"
)

# Apply filters
filtered_df = matched_df.copy()

if filter_option == "Matched Only":
    filtered_df = filtered_df[filtered_df['Matched Room Type'].notna() & (filtered_df['Matched Room Type'] != '')]
elif filter_option == "Unmatched Only":
    filtered_df = filtered_df[filtered_df['Matched Room Type'].isna() | (filtered_df['Matched Room Type'] == '')]
elif filter_option == "Needs Review":
    filtered_df = filtered_df[filtered_df['Review Needed'] == True]
elif filter_option == "High Confidence":
    filtered_df = filtered_df[filtered_df['Confidence'] >= 0.9]

st.markdown(f"**Showing {len(filtered_df)} of {len(matched_df)} rooms**")

# --- EDITABLE RESULTS TABLE ---
# Get available room types for dropdown
available_types = st.session_state['roomtype']['Number'].astype(str).tolist()
type_descriptions = st.session_state['roomtype']['Description'].tolist()
type_options = [f"{num} - {desc}" for num, desc in zip(available_types, type_descriptions)]

# Function to determine confidence status color
def get_confidence_status(confidence):
    if pd.isna(confidence):
        return "🔴"
    elif confidence >= 0.8:
        return "🟢"
    elif confidence >= 0.6:
        return "🟡"
    else:
        return "🔴"

# Add status column
filtered_df['Status'] = filtered_df['Confidence'].apply(get_confidence_status)

######################################################################################################################################################
# Display editable table
if len(filtered_df) > 0:
    # Select columns to display
    display_columns = ['Room Number', 'Room Description', 'Matched Room Type Display', 'Confidence', 'Status']
    display_columns = [col for col in display_columns if col in filtered_df.columns]

    # Reset index for proper editing
    filtered_df_display = filtered_df[display_columns].reset_index(drop=True)

    # Create editable dataframe
    edited_df = st.data_editor(
        filtered_df_display,
        column_config={
            "Matched Room Type": st.column_config.SelectboxColumn(
                "Matched Room Type",
                help="Click to change the room type",
                width="medium",
                options=available_types,
                required=False,
            ),
            "Confidence": st.column_config.NumberColumn(
                "Confidence",
                help="Matching confidence score",
                format="%.2f",
                width="small",
            ),
            "Status": st.column_config.TextColumn(
                "Status",
                help="🟢 Good (≥0.8) | 🟡 Medium (0.6-0.8) | 🔴 Low (<0.6)",
                width="small",
            ),
        },
        disabled=["Room Number", "Room Description", "Confidence", "Status"],
        hide_index=True,
        use_container_width=True,
        height=400,
        key="data_editor"
    )

    # Update session state with edited data
    if st.button("💾 Save Changes", type="primary"):
        # Get the original indices from filtered_df
        original_indices = filtered_df['Original Index'].values

        # Update the matched_results in session state
        for i, row in edited_df.iterrows():
            if i < len(original_indices):
                original_idx = original_indices[i]
                st.session_state['matched_results'].loc[original_idx, 'Matched Room Type'] = row['Matched Room Type']

        st.success("✅ Changes saved!")
        st.rerun()
else:
    st.info("No rooms match the current filters.")

st.markdown("---")

# --- NAVIGATION ---
if st.button("Next Step →", type="primary", use_container_width=True):
    st.session_state['current_step'] = st.session_state['current_step'] + 1
    st.success("Moving to next step...")
    # Navigate to next page when ready
    # st.switch_page("pages/page_valueestimation.py")

# --- PROGRESS BAR ---
with my_bar:
    display_progressbar()