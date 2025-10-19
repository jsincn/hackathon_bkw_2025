import streamlit as st
import pandas as pd
import sys
import os

st.session_state['current_step'] = 6
# Add the parent directory to the Python path to import ui_functions
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ui_functions import styling, display_progressbar, display_message

# Import the HCA calculation function from the local test.py file
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
test_module_path = os.path.join(parent_dir, 'hca_estimation.py')
if os.path.exists(test_module_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("local_test", test_module_path)
    local_test = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(local_test)
else:
    local_test = None

# --- PAGE CONFIG ---
st.set_page_config(page_title="Plan Smart", layout="wide")

styling()

# --- PROGRESS BAR WITH STEPS ---
my_bar = st.empty()

# --- MAIN LAYOUT ---
top_col1, top_col2 = st.columns([3, 7])

# LEFT: CHAT / INSTRUCTIONS BOX
with top_col1:
    st.subheader("Instructions")
    display_message()
    st.markdown('</div>', unsafe_allow_html=True)

# RIGHT: HCA CALCULATIONS DISPLAY AND EDITING
with top_col2:
    st.subheader("Review and Edit HCA Calculation Results")
    
    # Check if we have the required data in session state
    if 'roomlist' in st.session_state and 'roomtype' in st.session_state:
        try:
            # Run HCA calculations using test.py
            with st.spinner("Running HCA calculations..."):
                # Get the dataframes from session state
                room_data = st.session_state['roomlist'].copy()
                room_types = st.session_state['roomtype'].copy()
                
                
                # Check if we have matched results from the matching process
                if 'matched_results' in st.session_state:
                    matched_results = st.session_state['matched_results']
                    
                    
                    # Merge the matched results back into room data
                    if 'Matched Room Type' in matched_results.columns:
                        # Create a mapping from room description to matched room type
                        room_type_mapping = dict(zip(
                            matched_results['Room Description'], 
                            matched_results['Matched Room Type']
                        ))
                        
                        
                        # Add the matched room types to the room data
                        room_data['Room Type Number'] = room_data['Room Description'].map(room_type_mapping)
                
                        # Handle unmatched rooms by assigning them a default room type
                        unmatched_rooms = room_data['Room Type Number'].isna().sum()
                        if unmatched_rooms > 0:
                            st.warning(f"⚠️ {unmatched_rooms} rooms were not matched. Assigning default room type.")
                            default_room_type = str(room_types['Number'].iloc[0]) if len(room_types) > 0 else '1'
                            room_data['Room Type Number'] = room_data['Room Type Number'].fillna(default_room_type)
                        
                        # Convert room type numbers to string to ensure compatibility with merge
                        room_data['Room Type Number'] = room_data['Room Type Number'].astype(str)
                        room_types['Number'] = room_types['Number'].astype(str)
                        
                
                
                # Check if we have room type assignments
                if 'Room Type Number' not in room_data.columns:
                    st.warning("No room type assignments found in room data.")
                    st.info("This means the rooms haven't been matched to room types yet.")
                    
                    # Provide options for the user
                    st.markdown("**Options:**")
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        if st.button("Use Default Room Type", type="primary"):
                            # Assign a default room type (office/workspace) to all rooms
                            room_data['Room Type Number'] = '1'  # Assuming '1' is office type
                            st.session_state['roomlist'] = room_data
                            st.rerun()
                    
                    with col2:
                        if st.button("Go Back to Matching"):
                            st.switch_page("pages/page_5.py")
                    
                    st.stop()
                
                # Use the h_c_a_calculation function from test.py
                if local_test is None:
                    raise ImportError("Could not import hca_estimation.py module")
                
                # Since we have the data in memory, we need to simulate what test.py does
                # but with our session state data instead of file paths
                
                # Check if we have room type assignments
                if 'Room Type Number' not in room_data.columns or room_data['Room Type Number'].isna().all():
                    st.warning("⚠️ No room type assignments found in room data. Using default room type for all rooms.")
                    # Assign default room type (use the first room type from room_types)
                    default_room_type = str(room_types['Number'].iloc[0]) if len(room_types) > 0 else '1'
                    room_data['Room Type Number'] = default_room_type
                    st.info(f"Assigned default room type: {default_room_type}")
                    
                    # Ensure data types are compatible
                    room_data['Room Type Number'] = room_data['Room Type Number'].astype(str)
                    room_types['Number'] = room_types['Number'].astype(str)
                
                
                merged = room_data.merge(
                    room_types,
                    left_on="Room Type Number",
                    right_on="Number",
                    how="left"
                )
                
                
                # Add default number of persons if not present
                if "Number of Persons/Objects" not in merged.columns:
                    merged["Number of Persons/Objects"] = 1  # Default to 1 person per room
                
                # Convert all numeric columns to proper types
                numeric_columns = [
                    "Area (m²)",
                    "Heating Load (W/m²)", 
                    "Total Cooling Load Per Area (W/m²)",
                    "Number of Persons/Objects",
                    "Min Outside Air Flow Per Person (m³/h*Pers)",
                    "Min Outside Air Flow Per Area (m³/h*m²)"
                ]
                
                
                for col in numeric_columns:
                    if col in merged.columns:
                        merged[col] = pd.to_numeric(merged[col], errors="coerce").fillna(0)
                    else:
                        # Set default values for missing columns
                        if col == "Min Outside Air Flow Per Person (m³/h*Pers)":
                            merged[col] = 30  # Default: 30 m³/h per person
                        elif col == "Min Outside Air Flow Per Area (m³/h*m²)":
                            merged[col] = 1.5  # Default: 1.5 m³/h per m²
                        elif col == "Number of Persons/Objects":
                            merged[col] = 1  # Default: 1 person per room
                        elif col == "Heating Load (W/m²)":
                            merged[col] = 50  # Default: 50 W/m² for heating load
                        elif col == "Total Cooling Load Per Area (W/m²)":
                            merged[col] = 30  # Default: 30 W/m² for cooling load
                        else:
                            merged[col] = 0  # Default: 0 for other missing columns

                # Apply the same calculations as test.py
                merged["Heating (kW)"] = (merged["Area (m²)"] * merged["Heating Load (W/m²)"]) / 1000
                merged["Cooling (kW)"] = (merged["Area (m²)"] * merged["Total Cooling Load Per Area (W/m²)"]) / 1000
                
                # Calculate ventilation airflow
                merged["Ventilation Airflow (m³/h)"] = (
                    merged["Number of Persons/Objects"] * merged["Min Outside Air Flow Per Person (m³/h*Pers)"] +
                    merged["Area (m²)"] * merged["Min Outside Air Flow Per Area (m³/h*m²)"]
                )
                

                results_df = merged
                
            
            st.success(f"HCA calculations completed! Processed {len(results_df)} rooms.")
            
            # Display the results in an editable format - show only key columns
            st.markdown("**HCA Calculation Results - Edit values below if needed:**")
            st.info("💡 You can edit the Heating (kW), Cooling (kW), and Ventilation Airflow (m³/h) values directly in the table below. Click 'Save Changes' to save your modifications.")
            
            # Select only the essential columns for display
            display_columns = [
                'Room Number', 
                'Room Description', 
                'Area (m²)', 
                'Heating (kW)', 
                'Cooling (kW)', 
                'Ventilation Airflow (m³/h)'
            ]
            
            # Filter to only show available columns
            available_display_columns = [col for col in display_columns if col in results_df.columns]
            display_df = results_df[available_display_columns].copy()
            
            # Use Streamlit's data editor for editable table
            edited_df = st.data_editor(
                display_df,
                use_container_width=True,
                num_rows="dynamic",
                key="hca_results_editor",
                height=400,
                column_config={
                    # Make calculated columns editable
                    "Heating (kW)": st.column_config.NumberColumn("Heating (kW)", format="%.2f"),
                    "Cooling (kW)": st.column_config.NumberColumn("Cooling (kW)", format="%.2f"),
                    "Ventilation Airflow (m³/h)": st.column_config.NumberColumn("Ventilation Airflow (m³/h)", format="%.0f"),
                    # Keep other columns read-only
                    "Area (m²)": st.column_config.NumberColumn("Area (m²)", format="%.2f", disabled=True),
                    "Room Number": st.column_config.TextColumn("Room Number", disabled=True),
                    "Room Description": st.column_config.TextColumn("Room Description", disabled=True)
                }
            )
            
            # Add save button for edited values
            col1, col2, col3 = st.columns([1, 1, 1])
            
            with col2:
                if st.button("💾 Save Changes", type="primary", use_container_width=True):
                    # Store the edited data in session state
                    st.session_state['edited_hca_results'] = edited_df
                    
                    # Update the main results dataframe with edited values
                    for idx, row in edited_df.iterrows():
                        room_num = row['Room Number']
                        # Find the corresponding row in results_df and update it
                        mask = results_df['Room Number'] == room_num
                        if mask.any():
                            results_df.loc[mask, 'Heating (kW)'] = row['Heating (kW)']
                            results_df.loc[mask, 'Cooling (kW)'] = row['Cooling (kW)']
                            results_df.loc[mask, 'Ventilation Airflow (m³/h)'] = row['Ventilation Airflow (m³/h)']
                    
                    # Store updated results in session state
                    st.session_state['hca_results'] = results_df
                    
                    st.success("✅ HCA calculation values saved successfully!")
                    st.rerun()
            
            # Store the edited data in session state (for display purposes)
            st.session_state['edited_hca_results'] = edited_df
            
        except Exception as e:
            st.error(f"Error processing HCA calculations: {str(e)}")
            st.info("Please make sure you have uploaded the required files in the previous steps.")
            
            # Fallback: show sample data for demonstration
            st.markdown("**Sample HCA results (for demonstration):**")
            sample_data = pd.DataFrame({
                'Room Number': ['R001', 'R002', 'R003', 'R004', 'R005'],
                'Room Description': ['Office', 'Meeting Room', 'Storage', 'Kitchen', 'WC'],
                'Area (m²)': [25.0, 15.0, 30.0, 12.0, 8.0],
                'Heating (kW)': [3.75, 2.25, 4.50, 1.80, 1.20],
                'Cooling (kW)': [2.50, 1.50, 3.00, 1.20, 0.80],
                'Ventilation Airflow (m³/h)': [125, 75, 150, 60, 40]
            })
            
            edited_df = st.data_editor(
                sample_data,
                use_container_width=True,
                num_rows="dynamic",
                key="sample_hca_editor",
                height=300
            )
            st.session_state['edited_hca_results'] = edited_df
            
    else:
        st.warning("No data available. Please go back and upload the required files.")
        st.info("You need to upload roomlist and roomtype files first.")

st.markdown("---")

# --- NAVIGATION ---
if st.button("Fortsetzen", type="primary", use_container_width=True):
    st.session_state['current_step'] = st.session_state['current_step'] + 1
    st.success("Moving to next step...")
    # Navigate to page 7
    st.switch_page("pages/page_7.py")

# Progressbar
with my_bar:
    display_progressbar()
