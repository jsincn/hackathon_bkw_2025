import pandas as pd
def load_room_types(uploaded_file) -> pd.DataFrame:
    rt_df = pd.read_excel(uploaded_file, skiprows=3, header=[0, 1, 2, 3, 4])
    # === CLEAN UP THE HEADER ===
    # Combine multi-level headers into one readable header name
    rt_df.columns = [
        " | ".join([str(x) for x in col if pd.notna(x) and "Unnamed" not in x]).strip()
        for col in rt_df.columns.values
    ]
    
    
    rt_df = rt_df.dropna(axis=1, how='all')
    # Keep only the specified columns
    columns_to_keep = [col for col in rt_df.columns if any(keyword in col for keyword in [
        'Nr.', 'Bezeichnung', 'stat. Wärmeversorgung', 'stat. Kälteversorgung', 'Raumlufttechnik'
    ])]
    rt_df = rt_df[columns_to_keep]
    return rt_df
