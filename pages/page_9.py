import streamlit as st
from pathlib import Path
from io import StringIO
import pandas as pd
import os
from cost_estimation import estimate_raumheizkosten, estimate_waermeverteilungskosten, estimate_raumkuehlkosten
from ui_functions import styling, process_file, display_progressbar,display_message, generateTemplateButton, generateButtons

# --- PAGE CONFIG ---
st.set_page_config(page_title="Plan Smart", layout="wide")
styling()

# --- PROGRESS BAR WITH STEPS ---
my_bar = st.empty()
st.session_state['current_step'] = 9

# --- MAIN LAYOUT ---
top_col1, top_col2 = st.columns([3, 7])

# LEFT: CHAT / INSTRUCTIONS BOX
# The messages can be implemented in ui_functions
with top_col1:
    display_message()

# --- LOWER SECTION: RESULTS + REPORT BUTTON ---
bottom_col1, bottom_col2, bottom_col3 = st.columns([2,6,2])

# --- Example data ---
helps = {
    "Heizkörper" : "Menge in Stück * Einheitskosten pro Stück",
    "Fußbodenheizung": "Menge in m2 * Einheitskosten pro m2",
    "Betonkernaktivierung": "Menge in m2 * Einheitskosten pro m2",
    "Bodenkonvektor": "Menge in Meter * Einheitskosten pro Meter",
    "Umluftheizgeräte": "Menge in Stück * Einheitskosten pro Stück",
    "Umluftkühler" : "Menge in Stück * Einheitskosten pro Stück",
    "Kühldecke": "Menge in m2 * Einheitskosten pro m2",
    "Klimaschrank": "Menge in m2 * Einheitskosten pro m2",
}

heating_mapping = {i: device for i, device in enumerate(st.session_state.saved_data['Category'])}
cooling_mapping = {i: device for i, device in enumerate(st.session_state.cool_data['Category'])}


df, total_cost = estimate_raumheizkosten(st.session_state['matched_results'], heating_mapping)
df_cooling, total_cost_cooling = estimate_raumkuehlkosten(st.session_state['matched_results'], cooling_mapping)
st.session_state['heating_cost'] = df
st.session_state['cooling_cost'] = df_cooling

with bottom_col2:
    heating, cooling, ventilation = st.tabs(["Heizungskosten", "Kühlkosten", "Lüftungskosten"])
    
    with heating:
        st.subheader("Heizungskosten")
        
        # --- Display cost boxes with tooltips ---
        for i, row in df.iterrows():
            label = row["Raumheizung"]
            value = f"{row['Gesamtkosten']:.2f} €"
            explanation = (
                f"Gesamtkosten = Gesamtmenge ({row['Gesamtmenge']:.2f} {row['Masseinheit']}) "
                f"× Einheitskosten ({row['Einheitskosten']} €/ {row['Masseinheit']})"
            )
            
            with st.container(border=True):
                col_1, col_2,col_3, col_4 = st.columns([1,2,1,1])
                with col_2:
                    st.text(label)
                with col_3:
                    st.text(value, help=helps[label])
            
            st.markdown('</div>', unsafe_allow_html=True)
        
        # --- Horizontal line ---
        st.markdown("<hr>", unsafe_allow_html=True)
        
        # --- Total cost summary ---
        col_1, col_2,col_3, col_4 = st.columns([1,2,1,1])
        total_cost = df["Gesamtkosten"].sum()
        with col_2:
            st.text("Gesamtkosten")
        with col_3:
            st.text(total_cost)

        total_cost = df["Gesamtkosten"]
        
    with cooling:
        st.subheader("Kühlkosten")
        # --- Display cost boxes with tooltips ---
        for i, row in df_cooling.iterrows():
            label = row["Raumkühlsystem"]
            value = f"{row['Gesamtkosten']:.2f} €"
            

            with st.container(border=True):
                col_1, col_2,col_3, col_4 = st.columns([1,2,1,1])
                with col_2:
                    st.text(label)
                with col_3:
                    st.text(value, help=helps[label])

        st.markdown('</div>', unsafe_allow_html=True)

        # --- Horizontal line ---
        st.markdown("<hr>", unsafe_allow_html=True)

        # --- Total cost summary ---
        col_1, col_2,col_3, col_4 = st.columns([1,2,1,1])
        total_cost = df_cooling["Gesamtkosten"].sum()
        with col_2:
            st.text("Gesamtkosten")
        with col_3:
            st.text(total_cost)
        total_cost = df_cooling["Gesamtkosten"]

button_left, button_right = st.columns([8,2])

with button_right:
    st.markdown("\n\n ")
    st.markdown("\n\n ")
    st.markdown("\n\n ")
    generateTemplateButton()
    
    # Download CSV button
    csv_data = df.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Download CSV",
        data=csv_data,
        file_name="heating_costs.csv",
        mime="text/csv",
        use_container_width=True,
    )

# Navigation
generateButtons()

# Progressbar
with my_bar:
    display_progressbar()