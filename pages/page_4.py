import streamlit as st
import time
from matching.matching_helper import perform_matching
from ui_functions import styling, display_progressbar

# --- PAGE CONFIG ---
st.set_page_config(page_title="Plan Smart - Processing", layout="wide")
styling()

# --- PROGRESS BAR ---
my_bar = st.empty()

# Center content
col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    st.markdown("<h2 style='text-align: center;'>🔄 Processing Your Data</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #666;'>Please wait while we match your rooms...</p>", unsafe_allow_html=True)
    
    # Create a placeholder for the spinner and progress
    status_placeholder = st.empty()
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    # Check if data exists
    if 'roomlist' not in st.session_state or 'roomtype' not in st.session_state:
        st.error("⚠️ No data found. Please go back and upload files.")
        if st.button("← Go Back"):
            st.switch_page("pages/page_upload2.py")
        st.stop()
    
    # Perform matching with progress updates
    try:
        status_text.markdown("**Step 1/3:** Analyzing room descriptions...")
        progress_bar.progress(10)
        time.sleep(0.5)
        
        status_text.markdown("**Step 2/3:** Matching room types...")
        progress_bar.progress(40)
        
        # Perform the actual matching
        matched_df = perform_matching(
            st.session_state['roomlist'],
            st.session_state['roomtype']
        )
        
        progress_bar.progress(80)
        status_text.markdown("**Step 3/3:** Finalizing results...")
        time.sleep(0.5)
        
        # Store results in session state
        st.session_state['matched_results'] = matched_df
        
        progress_bar.progress(100)
        status_text.markdown("**✅ Complete!** Redirecting to results...")
        time.sleep(1)
        
        # Move to next page
        st.session_state['current_step'] = st.session_state.get('current_step', 0) + 1
        st.switch_page("pages/page_5.py")
        
    except Exception as e:
        progress_bar.empty()
        status_text.empty()
        st.error(f"❌ Error during matching: {str(e)}")
        st.markdown("---")
        if st.button("← Go Back and Try Again"):
            st.switch_page("pages/page_upload2.py")

# --- PROGRESS BAR ---
with my_bar:
    display_progressbar()