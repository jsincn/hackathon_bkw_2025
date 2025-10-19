import streamlit as st
import pandas as pd
import numpy as np


#According to Project 7 cost estimation sheet
cost = {
    "Heizkörper": 550,
    "Fußbodenheizung": 65,
    "Betonkernaktivierung": 50,
    "Bodenkonvektor": 480,
    "Umluftheizgeräte": 2750,
    "Kühldecke":220,
    "Umluftkühler": 3000,
    "Klimaschrank": 25000,   
}

cost_per_m2 = {
        'Verteiler/Sammler/Rohrleitungen': 17,
        'Armaturen' : 8.5,
        'Dämmung': 6.5,
    }

measures = {
    "Heizkörper": "stk",
    "Fußbodenheizung": "m2",
    "Betonkernaktivierung": "m2",
    "Bodenkonvektor": "m",
    "Umluftheizgeräte": "stk"
}

cooling_measures = {
    "Kühldecke":"m2",
    "Umluftkühler": "stk",
    "Klimaschrank": "stk",
}
def estimate_raumheizkosten(room_data: pd.DataFrame, type_to_device_dict : dict) -> pd.DataFrame:
    """
    Estimate Raumheizkosten (space heating costs) based on room data.
    
    Parameters:
    room_data (pd.DataFrame): DataFrame containing room data with necessary columns.
    type_to_device_dict (dict): Mapping of room type numbers to heating device types.
    Returns:
    pd.DataFrame: DataFrame with estimated Raumheizkosten added.
    double: total costs
    """
    heat_df = room_data[['Matched Room Type','Area (m²)']].copy()
    def map_room_type_to_device(room_type_num):
        if pd.isna(room_type_num) or room_type_num == '' or room_type_num == 'None':
            return None
        room_type_str = str(room_type_num).strip()
        return type_to_device_dict.get(int(room_type_str), None)
    
    heat_df["Raumheizung"] = heat_df['Matched Room Type'].map(map_room_type_to_device)
    heat_df.dropna(subset=['Raumheizung'], inplace=True)
    heat_df['Masseinheit'] = heat_df["Raumheizung"].map(measures)
    #   Calculate total quantities and costs per heating type, for each heating type, consider its measure
    def aggregate_group(g: pd.DataFrame):
        unit = g.name[1]
        if unit == 'stk':
            return len(g)
        elif unit == 'm2':
            return g['Area (m²)'].astype(float).sum()
        elif unit == 'm':
            # Assume square room: perimeter approx = 4 * sqrt(area); we approximate linear meters as sqrt(area)
            return np.sqrt(g['Area (m²)'].astype(float)).astype(int).sum()
        return 0
        

    # groupby.apply returns a Series; convert to DataFrame with proper column name
    calc_over_heat_types = (
        heat_df
        .groupby(['Raumheizung', 'Masseinheit'])
        .apply(aggregate_group)
        .reset_index(name='Gesamtmenge')
    )
    calc_over_heat_types['Einheitskosten'] = calc_over_heat_types["Raumheizung"].map(cost)
    calc_over_heat_types['Gesamtkosten'] = calc_over_heat_types['Gesamtmenge'] * calc_over_heat_types['Einheitskosten']
    total_costs = calc_over_heat_types['Gesamtkosten'].sum()
    return calc_over_heat_types, total_costs

def estimate_raumkuehlkosten(room_data: pd.DataFrame, type_to_device_dict : dict) -> pd.DataFrame:
    """
    Estimate Raumheizkosten (space heating costs) based on room data.
    
    Parameters:
    room_data (pd.DataFrame): DataFrame containing room data with necessary columns.
    type_to_device_dict (dict): Mapping of room type numbers to cooling device types.
    Returns:
    pd.DataFrame: DataFrame with estimated Raumheizkosten added.
    double: total costs
    """
    cool_df = room_data[['Matched Room Type','Area (m²)']].copy()
    def map_room_type_to_device(room_type_num):
        if pd.isna(room_type_num) or room_type_num == '' or room_type_num == 'None':
            return None
        room_type_str = str(room_type_num).strip()
        return type_to_device_dict.get(int(room_type_str), None)
    
    cool_df["Raumkühlsystem"] = cool_df['Matched Room Type'].map(map_room_type_to_device)
    cool_df.dropna(subset=['Raumkühlsystem'], inplace=True)
    cool_df['Masseinheit'] = cool_df["Raumkühlsystem"].map(cooling_measures)
    #   Calculate total quantities and costs per heating type, for each heating type, consider its measure
    def aggregate_group(g: pd.DataFrame):
        unit = g.name[1]
        if unit == 'stk':
            return len(g)
        elif unit == 'm2':
            return g['Area (m²)'].astype(float).sum()
        return 0
        

    # groupby.apply returns a Series; convert to DataFrame with proper column name
    calc_over_cool_types = (
        cool_df
        .groupby(['Raumkühlsystem', 'Masseinheit'])
        .apply(aggregate_group)
        .reset_index(name='Gesamtmenge')
    )
    st.write(calc_over_cool_types)

    calc_over_cool_types['Einheitskosten'] = calc_over_cool_types["Raumkühlsystem"].map(cost)
    calc_over_cool_types['Gesamtkosten'] = calc_over_cool_types['Gesamtmenge'] * calc_over_cool_types['Einheitskosten']
    total_costs = calc_over_cool_types['Gesamtkosten'].sum()
    return calc_over_cool_types, total_costs

def estimate_waermeverteilungskosten(room_data: pd.DataFrame) -> pd.DataFrame:
    """
    Estimate Wärmeverteilungskosten (heat distribution costs) based on room data.
    
    Parameters:
    room_data (pd.DataFrame): DataFrame containing room data with necessary columns.
    
    Returns:
    pd.DataFrame: DataFrame with estimated Wärmeverteilungskosten added.
    int: total cost
    """
    total_square_meters = room_data['Fläche'].sum()
    print(total_square_meters)

    sum = 0
    for item, price in cost_per_m2.items():
        item_cost = total_square_meters * price
        sum += item_cost
    print(sum)

    result = pd.DataFrame(cost_per_m2.items(), columns=['Item', 'Price per m2'])
    result['Total Cost'] = result['Price per m2'] * total_square_meters
    return result, sum

def estimate_waermeerzeugungskosten(room_data: pd.DataFrame) -> pd.DataFrame:
    """
    Estimate Wärmeerzeugungskosten (heat generation costs) based on room data.
    
    Parameters:
    room_data (pd.DataFrame): DataFrame containing room data with necessary columns.
    
    Returns:
    pd.DataFrame: DataFrame with estimated Wärmeerzeugungskosten added.
    """
   
    
    return room_data