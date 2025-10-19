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
    display_message()


# --- LOWER SECTION: RESULTS + REPORT BUTTON ---
bottom_col1, bottom_col2, bottom_col3 = st.columns([2,6,2])

# --- Example data ---
helps = [
    "Help Raumheizung",
    "Help Masseinheit",
    "Help Gesamtmenge",
    "Help Einheitskosten",
    "Help Gesamtkosten",
]
data = {
    "Raumheizung": ["Betonkernaktivierung", "Bodenkonvektor", "Fußbodenheizung", "Heizkörper", "Umluftheizgeräte"],
    "Masseinheit": ["m2", "m", "m2", "stk", "stk"],
    "Gesamtmenge": [98.0, 9.848858, 823.0, 76.0, 14.0],
    "Einheitskosten": [15, 5, 10, 2, 8],
    "Gesamtkosten": [1470.0, 49.244289, 8230.0, 152.0, 112.0]
}
df = pd.DataFrame(data)
with bottom_col2:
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
                st.text(value, help=helps[i])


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

button_left, button_right = st.columns([8,2])
with button_right:
    st.markdown("\n\n   ")
    st.markdown("\n\n   ")
    st.markdown("\n\n   ")  
    generateTemplateButton()

# Progressbar
with my_bar:
    display_progressbar()