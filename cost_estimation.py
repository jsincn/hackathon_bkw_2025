import pandas as pd
import numpy as np

type_to_device = {
    1.0: "Heizkörper",
    2.0: "Fußbodenheizung",
    3.0: "Fußbodenheizung",
    4.0: "Betonkernaktivierung",
    5.0: "Bodenkonvektor",
    6.0: "Umluftheizgeräte",
    7.0: "Umluftheizgeräte",
    8.0: "Heizkörper",
    9.0: "Heizkörper",
    10.0: "Heizkörper",
    11.0: "Heizkörper",
    12.0: "Heizkörper",
    13.0: "Bodenkonvektor",
    14.0: "Fußbodenheizung",
    15.0: "Fußbodenheizung",
    16.0: "Fußbodenheizung",
    17.0: "Fußbodenheizung",
    18.0: "Heizkörper",
    19.0: "Heizkörper",
    20.0: "Heizkörper"
}
#According to Project 7 cost estimation sheet
cost = {
    "Heizkörper": 550,
    "Fußbodenheizung": 65,
    "Betonkernaktivierung": 50,
    "Bodenkonvektor": 480,
    "Umluftheizgeräte": 2750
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

    heat_df = room_data[['Room Type Number','Fläche']].copy()
    heat_df["Raumheizung"] = heat_df['Room Type Number'].map(type_to_device_dict)
    heat_df['Masseinheit'] = heat_df["Raumheizung"].map(measures)
    #   Calculate total quantities and costs per heating type, for each heating type, consider its measure
    calc_over_heat_types = heat_df.groupby(['Raumheizung', "Masseinheit"]).apply(
        lambda g: len(g) if g.name[1] == 'stk' 
        else (g['Fläche']).sum() if g.name[1] == 'm2'
        else np.sqrt(g['Fläche'].astype(float)).astype(int).sum() # for 'm' measure, we just assume that room is a square and the heating device is along a wall
    ).reset_index(name='Gesamtmenge')

    calc_over_heat_types['Einheitskosten'] = calc_over_heat_types["Raumheizung"].map(cost)
    calc_over_heat_types['Gesamtkosten'] = calc_over_heat_types['Gesamtmenge'] * calc_over_heat_types['Einheitskosten']
    total_costs = calc_over_heat_types['Gesamtkosten'].sum()
    return calc_over_heat_types, total_costs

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