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
        st.write("### Uploaded Files")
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
        case 2: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Room Assignment")
        case 3: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Value Estimation")
        case 4: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Cost Estimation")
        case 5: st.progress((int(100/number_of_all_steps)*st.session_state['current_step']), text="Report")

def display_message():
    chat_messages = [
        "",
        ":material/emoji_people: Welcome to the Estimation Assistant!\n\n We will start the process by uploading the roomdata.",
        ":material/folder: Please upload your room documents on the right.",
        "🧮 I will estimate room values and calculate costs for you.",
        "📊 When ready, click 'Generate Report' below.",
        "📊 When ready, click 'Generate Report' below.",
        "📊 When ready, click 'Generate Report' below.",
        "📊 When ready, click 'Generate Report' below.",
        "🧮 We calculated the Heatingcost for you."
    ]
    st.markdown(chat_messages[st.session_state['current_step']])

def generateTemplateButton():
    if st.button("Export Report", use_container_width=True):
        st.success("Report generation started...")
def generateNextButton():
    if (st.session_state['current_step'] < st.session_state['number_of_all_steps']):
        if st.button("Next", use_container_width=True):
            st.session_state['current_step'] += 1
            st.switch_page(f"pages/page_{st.session_state['current_step']}.py")
def generateBackButton():
    if (st.session_state['current_step'] > 0):
        if st.button("Back", use_container_width=True):
            st.session_state['current_step'] -= 1
            st.switch_page(f"pages/page_{st.session_state['current_step']}.py")

    

