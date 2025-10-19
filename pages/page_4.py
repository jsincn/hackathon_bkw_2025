import streamlit as st
import time
from matching.matching_helper import perform_matching
from ui_functions import styling, display_progressbar

styling()

# --- PROGRESS BAR ---
my_bar = st.empty()
st.session_state['current_step'] = 4

# Center content
col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    st.markdown("<h2 style='text-align: center;'>🔄 Ihre Daten werden verarbeitet </h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #666;'>Bitte warten sie, bis wir die Räume identifiziert haben...</p>", unsafe_allow_html=True)
    
    # Create a placeholder for the spinner and progress
    status_placeholder = st.empty()
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    # Check if data exists
    if 'roomlist' not in st.session_state or 'roomtype' not in st.session_state:
        st.error("⚠️ Daten nicht gefunden. Bitte gehen Sie zurück und laden die Daten hoch.")
        if st.button("← Zurück"):
            st.switch_page("pages/page_2.py")
        st.stop()
    
    # Perform matching with progress updates
    try:
        status_text.markdown("**Step 1/3:** Raumbeschreibungen werden analysiert...")
        progress_bar.progress(10)
        time.sleep(0.5)
        
        status_text.markdown("**Step 2/3:** Raumtypen werden zugeordnet...")
        progress_bar.progress(40)
        
        # Perform the actual matching
        matched_df = perform_matching(
            st.session_state['roomlist'],
            st.session_state['roomtype']
        )
        
        progress_bar.progress(80)
        status_text.markdown("**Step 3/3:** Ergebnisse werden finalisiert...")
        time.sleep(0.5)
        
        # Store results in session state
        st.session_state['matched_results'] = matched_df
        
        progress_bar.progress(100)
        status_text.markdown("**:material/check_circle: Fertig!** Wir leiten Sie weiter zu den Ergebnissen...")
        time.sleep(1)
        
        # Move to next page
        st.session_state['current_step'] = st.session_state.get('current_step', 0) + 1
        st.switch_page("pages/page_5.py")
        
    except Exception as e:
        progress_bar.empty()
        status_text.empty()
        st.error(f"❌ Fehler bei der Zuordnung: {str(e)}")
        st.markdown("---")
        if st.button("← Bitte gehen Sie zurück und versuchen es erneut."):
            st.switch_page("pages/page_2.py")

# --- PROGRESS BAR ---
with my_bar:
    display_progressbar()