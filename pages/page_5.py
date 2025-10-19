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
matched_df = st.session_state['matched_results']

# Add 'Original Index' column if it doesn't exist
if 'Original Index' not in matched_df.columns:
    matched_df['Original Index'] = matched_df.index
    st.session_state['matched_results'] = matched_df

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

# Display editable table
if len(filtered_df) > 0:
    # Select columns to display
    display_columns = ['Room Number', 'Room Description', 'Matched Room Type', 'Confidence', 'Status']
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
        st.session_state['matched_results']['Matched Room Type'] = edited_df['Matched Room Type'].copy()
        
        st.success("✅ Changes saved!")
        st.rerun()
else:
    st.info("No rooms match the current filters.")

st.markdown("---")

# --- NAVIGATION ---
if st.button("Next Step →", type="primary", use_container_width=True):
    st.session_state['current_step'] = st.session_state['current_step'] + 1
    st.success("Moving to HCA calculations review...")
    # Navigate to page 6 for HCA calculations review
    st.switch_page("pages/page_6.py")

# --- PROGRESS BAR ---
with my_bar:
    display_progressbar()