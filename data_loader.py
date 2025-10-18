import pandas as pd


def load_room_types(uploaded_file) -> pd.DataFrame:
    rt_df = pd.read_excel(uploaded_file, skiprows=3, header=[0, 1, 2, 3, 4])
    # === CLEAN UP THE HEADER ===
    # Combine multi-level headers into one readable header name
    rt_df.columns = [
        " | ".join([str(x) for x in col if pd.notna(x) and "Unnamed" not in str(x)]).strip()
        for col in rt_df.columns.values
    ]
    
    
    rt_df = rt_df.dropna(axis=1, how='all')
    # Keep only the specified columns
    columns_to_keep = [col for col in rt_df.columns if any(keyword in col for keyword in [
        'Nr.', 'Bezeichnung', 'stat. Wärmeversorgung', 'stat. Kälteversorgung', 'Raumlufttechnik'
    ])]
    rt_df = rt_df[columns_to_keep]

    # Create a mapping of German column names to English terms
    column_mapping = {
        'Nr.': 'Number',
        'Bezeichnung': 'Description',
        'Raumlufttechnik | Raumtemperaturen | Raum-temperatur Winter | °C': 'Room Temperature Winter (°C)',
        'Raumlufttechnik | Raumtemperaturen | Raum-temperatur Sommer | °C': 'Room Temperature Summer (°C)',
        'Raumlufttechnik | Lüftung (gem. DIN EN 16789) | Mindest- Außenluft- Volumenstrom | nach Personen und Fläche | m³/h*Pers.': 'Min Outside Air Flow Per Person (m³/h*Pers)',
        'Raumlufttechnik | Lüftung (gem. DIN EN 16789) | Mindest- Außenluft- Volumenstrom | nach Personen und Fläche | m³/h*m²': 'Min Outside Air Flow Per Area (m³/h*m²)',
        'Raumlufttechnik | Zuluftanforderungen | Soll-ZUL-Temperatur | °C': 'Supply Air Temperature (°C)',
        'Raumlufttechnik | eigene Anmerkungen 1': 'HVAC Notes',
        'stat. Kälteversorgung | Kühllasten | nach Fläche | Summe nach Fläche | W/m²': 'Total Cooling Load Per Area (W/m²)',
        'stat. Kälteversorgung | Kühllasten | nach Fläche | Beleuchtung | W/m²': 'Lighting Cooling Load (W/m²)',
        'stat. Kälteversorgung | Kühllasten | nach Fläche | Fassade | W/m²': 'Facade Cooling Load (W/m²)',
        'stat. Kälteversorgung | Kühllasten | nach Fläche | zusätzl. innere Lasten | W/m²': 'Additional Internal Cooling Load (W/m²)',
        'stat. Kälteversorgung | Kühllasten | nach Personen  | nach Anzahl Personen | W/Pers.': 'Cooling Load Per Person (W/Pers)',
        'stat. Kälteversorgung | eigene Anmerkungen 1': 'Cooling Notes',
        'stat. Wärmeversorgung | Heizlasten | W/m²': 'Heating Load (W/m²)',
        'stat. Wärmeversorgung | eigene Anmerkungen 1': 'Heating Notes 1',
        'stat. Wärmeversorgung | eigene Anmerkungen 2': 'Heating Notes 2'
    }

    # Apply the mapping to rename columns
    rt_df = rt_df.rename(columns=column_mapping)
    return rt_df


def load_room_list(uploaded_file) -> pd.DataFrame:
    df = pd.read_excel(
        uploaded_file,
        skiprows=5,
        header=[0, 2],  # two-level header
    )

    # === CLEAN UP HEADER NAMES ===
    # Combine hierarchical headers into one string
    df.columns = [
        " | ".join([str(x) for x in col if pd.notna(x) and "Unnamed" not in str(x)]).strip()
        for col in df.columns.values
    ]

    df = df.dropna(axis=1, how='all')
    df = df.dropna(axis=0, how='all')
    print
    df = df[df["Gebäudeteil"] != "Teilergebnis/Summe"]
    df = df.dropna(subset=["Geschoss"], how='all')
    # Create a mapping of German column names to English terms
    column_mapping = {
        'Gebäudeteil': 'Building Part',
        'Geschoss': 'Floor',
        'Raum-Nr.': 'Room Number',
        'Raum-Bezeichnung': 'Room Description',
        'Nummer Raumtyp': 'Room Type Number',
        'Bezeichnung Raumtyp': 'Room Type Description',
        'Fläche | m²': 'Area (m²)',
        'Volumen | m³': 'Volume (m³)',
        'lichte Raumhöhe | m': 'Clear Room Height (m)',
        'Raum-temperatur Winter | °C': 'Room Temperature Winter (°C)',
        'Raum-temperatur Sommer | °C': 'Room Temperature Summer (°C)',
        'Raum \nAnforderung Luftfeuchte | % rel. Feuchte': 'Room Humidity Requirement (% rel. Humidity)',
        'Raum mit Sprinkler-schutz | ja / nein': 'Room with Sprinkler Protection (yes/no)',
        'Anzahl der Personen/ Gegenstände': 'Number of Persons/Objects'
    }
    df = df[[col for col in df.columns if col != ""]]
    # Apply the mapping to rename columns
    df = df.rename(columns=column_mapping)
    return df


def load_room_heating_types(uploaded_file) -> pd.DataFrame:
    df = pd.read_excel(
        uploaded_file,
        sheet_name="Leistungsermittlung KLT_HZG",
        skiprows=5,
        header=[0, 2],  # two-level header
    )

    # === CLEAN UP HEADER NAMES ===
    # Combine hierarchical headers into one string
    df.columns = [
        " | ".join([str(x) for x in col if pd.notna(x) and "Unnamed" not in str(x)]).strip()
        for col in df.columns.values
    ]

    df = df.dropna(axis=1, how='all')
    df = df.dropna(axis=0, how='all')
    df = df[df["Gebäudeteil"] != "Teilergebnis/Summe"]
    df = df.dropna(subset=["Geschoss"], how='all')
    # Create a mapping of German column names to English terms
    column_mapping = {
        'Gebäudeteil': 'Building Part',
        'Geschoss': 'Floor',
        'Raum-Nr.': 'Room Number',
        'Raum-Bezeichnung': 'Room Description',
        'Nummer Raumtyp': 'Room Type Number',
        'Bezeichnung Raumtyp': 'Room Type Description',
        'Fläche | m²': 'Area (m²)',
        'Volumen | m³': 'Volume (m³)',
        'Gesamt Heizlast | kW': 'Total Heating Load (kW)',
        'Gesamt Kühlast | kW': 'Total Cooling Load (kW)',
    }
    df = df[[col for col in df.columns if col != ""]]
    df = df[[col for col in df.columns if col in column_mapping.keys()]]
    # Apply the mapping to rename columns
    df = df.rename(columns=column_mapping)
    return df