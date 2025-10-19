import streamlit as st
from pathlib import Path
from io import StringIO
import pandas as pd
import os

from data_loader import load_room_list, load_room_types

def styling():
    # --- CUSTOM CSS FOR STYLING ---
    st.markdown("""
    <style>
    .progress-container {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 1rem;
    }
    .progress-step {
        flex: 1;
        text-align: center;
        position: relative;
        font-weight: 500;
    }
    .progress-step::before {
        content: '';
        position: absolute;
        top: 50%;
        left: 0;
        width: 100%;
        height: 4px;
        background-color: #ccc;
        z-index: -1;
    }
    .progress-step.active::before {
        background-color: #4CAF50;
    }
    .progress-label {
        background-color: white;
        padding: 4px 10px;
        border-radius: 8px;
    }
    .chat-box {
        background-color: #f5f5f5;
        border-radius: 10px;
        padding: 1rem;
        height: 300px;
        overflow-y: auto;
        border: 1px solid #ddd;
    }
    .result-box {
        background-color: #fafafa;
        border-radius: 10px;
        padding: 1rem;
        min-height: 200px;
        border: 1px solid #ddd;
    }
    .file-icon {
        font-size: 24px;
    }
    </style>
    """, unsafe_allow_html=True)

def process_file(file):
    # Display uploaded files
    if file:
        st.write("### Hochgeladene Dateien")
        file_icon = "📄"
        st.markdown(f"{file_icon} **{file.name}**")

        # Transform the files 
        # The program starts with roomlist
        if (st.session_state['current_step'] == 2):
            if 'roomlist_file_name' in st.session_state:
                st.markdown(f"{file_icon} **{st.session_state['roomlist_file_name']}**")
            st.session_state["roomtype"] = load_room_types(file)
            
        # Current Step 0
        else:
            st.session_state['roomlist'] = load_room_list(file)
            st.session_state['roomlist_file_name'] = file.name # store for later use
        
        return True
    return False

def display_progressbar():
    number_of_all_steps = st.session_state['number_of_all_steps']
    match st.session_state['current_step']:
        case 1: st.progress(1, text="Start")
        case 2: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Hochladen von Daten")
        case 3: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Datenübersicht")
        case 4: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Raumzuordnung")
        case 5: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Raumzuordnung")
        case 6: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="HCA Calculation")
        case 7: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Heizquellenzuordnung")
        case 8: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Kühlungszuordnung")
        case 9: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Kostenberechnung")
        case 10: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Bericht")

def display_message():
    chat_messages = [
        "",
        ":material/emoji_people: Willkommen! Diese Programm führt Sie durch den LP2-Schätzungsprozess der Gebäudeplanung.!\n\n Insbesondere wird folgendes behandelt: Zuordnung von Raumtypen, Schätzung von Heizkosten und Erstellung eines Erläuterungsbericht.\n\n Wir beginnen den Prozess mit dem Hochladen der Raumdaten.",
        ":material/folder: Bitte laden Sie rechts Ihre Raumdokumente hoch.",
        ":material/table: Diese Daten haben Sie hochgeladen, wenn Sie mit diesen Daten fortfahren wollen, drücken Sie auf Weiter.",
        "Laden",
        ":material/table_edit: In der Tabelle befinden die Zurodnungen der Räume zu den Raumtypen.\n\n Überprüfen Sie die Werte gerne auf Richtigkeit und passen Sie ungenaue Werte an. Da Programm weißt farblich darauf hin, wenn Werte nicht klar bestimmt werden konnten. Das Programm wird die nächsten Berechnungen mit den angepassen Werten durchführen.",
        ":material/table_edit: In der Tabelle befinden sich die Werte, die wir für Sie zur Kostenverteilung geschätzt haben.\n\n Überprüfen Sie die Werte gerne auf Richtigkeit und passen Sie sie in der Tabelle an. Das Programm wird die nächsten Berechnungen mit den angepassen Werten durchführen.",
        ":material/thermometer: Für die konkrete Schätzung der Heizkosten geben Sie bitte Ihre Haupheizquelle rechts an. \n\n Sie können außerdem gerne für jeden Raumtyp die passende Heizungskategorie in der Tabelle auswählen.",
        ":material/thermometer: Sie können gerne für jeden Raumtyp die passende Kühlungskategorie in der Tabelle auswählen.",
        ":material/euro: Im folgenden haben wir die berechneten Kosten pro Heizart beschrieben. \n\n Im nächsten Schritt können Sie einen Report erstellen.",
        ":material/analytics: Hier können Sie einen Report erstellen.",
    ]
    st.markdown(chat_messages[st.session_state['current_step']])

def generateTemplateButton():
    if st.button("Bericht exportieren", use_container_width=True):
        st.success("Berichtserstellung gestartet...")

def generateButtons():
    but1, but2 = st.columns([1,1])
    with but1:
        generateBackButton();
    with but2:
        generateNextButton();

def generateNextButton():
    if (st.session_state['current_step'] < st.session_state['number_of_all_steps']):
        if st.button("Fortsetzen", type="primary", use_container_width=True):
            st.success("Nächster Schritt...")
            st.session_state['current_step'] += 1
            st.switch_page(f"pages/page_{st.session_state['current_step']}.py")

def generateBackButton():
    if (st.session_state['current_step'] > 0):
        if st.button("Zurück", type="secondary", use_container_width=True):
            st.success("Schritt zurück...")
            st.session_state['current_step'] -= 1
            st.switch_page(f"pages/page_{st.session_state['current_step']}.py")



