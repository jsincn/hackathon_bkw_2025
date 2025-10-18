import os, glob
import pandas as pd
from data_loader import load_room_list, load_room_types

os.makedirs("outputs", exist_ok=True)

def h_c_a_calculation(roomdata_path, roomtype_path):

    room_data  = load_room_list(roomdata_path)
    room_types = load_room_types(roomtype_path)

    merged = room_data.merge(
        room_types,
        left_on="Room Type Number",
        right_on="Number",
        how="left"
    )

    merged["Heating (kW)"] = (pd.to_numeric(merged.get("Area (m²)"), errors="coerce") *
                              pd.to_numeric(merged.get("Heating Load (W/m²)"), errors="coerce"))/1000
    merged["Cooling (kW)"] = (pd.to_numeric(merged.get("Area (m²)"), errors="coerce") *
                              pd.to_numeric(merged.get("Total Cooling Load Per Area (W/m²)"), errors="coerce"))/1000

    for col in [
        "Number of Persons/Objects",
        "Area (m²)",
        "Raumlufttechnik | Lüftung (gem. DIN EN 16798) | Mindest- Außenluft- Volumenstrom | nach Personen und Fläche | m³/h*Pers.",
        "Raumlufttechnik | Lüftung (gem. DIN EN 16798) | Mindest- Außenluft- Volumenstrom | nach Personen und Fläche | m³/h*m²"
    ]:
        if col in merged.columns:
            merged[col] = pd.to_numeric(merged[col], errors="coerce").fillna(0)

    merged["Ventilation Airflow (m³/h)"] = (
        merged.get("Number of Persons/Objects", 0) *
        merged.get("Raumlufttechnik | Lüftung (gem. DIN EN 16798) | Mindest- Außenluft- Volumenstrom | nach Personen und Fläche | m³/h*Pers.", 0)
        + merged.get("Area (m²)", 0) *
        merged.get("Raumlufttechnik | Lüftung (gem. DIN EN 16798) | Mindest- Außenluft- Volumenstrom | nach Personen und Fläche | m³/h*m²", 0)
    )

    return merged


# roomdata_files = sorted(glob.glob("data/*_roomdata.xlsx"))

#for rd_path in roomdata_files:
#    base = os.path.basename(rd_path).replace("_roomdata.xlsx", "")
#    rt_path = f"data/{base}_roomtype.xlsx"

#    if not os.path.exists(rt_path):
#        continue

#    merged = h_c_a_calculation(rd_path, rt_path)

#    out_path = f"outputs/{base}_results.xlsx"
#    merged.to_excel(out_path, index=False)
