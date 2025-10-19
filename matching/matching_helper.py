"""
Matching Helper for Streamlit Integration
Simplified version of ProductionRoomMatcher for web UI
"""
import pandas as pd
import re
from typing import Dict, List, Optional, Tuple, Set
from collections import defaultdict
from matching.room_matcher import ProductionRoomMatcher, MatcherConfig
# Import configuration manager
from matching.config_manager import ConfigManager


def _build_mapping_from_roomtype_df(roomtype_df: pd.DataFrame) -> Dict[str, str]:
    """Build mapping dictionary from the room type dataframe.
    Expect columns like ['Code', 'Label'] OR tries to infer.
    """
    if roomtype_df is None or roomtype_df.empty:
        return {}
    # Try common column names
    label_col_candidates = [
        'Label', 'Bezeichnung', 'Room Type', 'Raumtyp', 'Description'
    ]
    code_col_candidates = [
        'Code', 'Nummer', 'ID', 'Typ Nummer', 'Room Type Code'
    ]
    label_col = next((c for c in label_col_candidates if c in roomtype_df.columns), None)
    code_col = next((c for c in code_col_candidates if c in roomtype_df.columns), None)
    if not label_col or not code_col:
        # Fallback: first two columns
        cols = list(roomtype_df.columns)
        if len(cols) >= 2:
            code_col, label_col = cols[0], cols[1]
        else:
            return {}
    mapping: Dict[str, str] = {}
    for _, r in roomtype_df.iterrows():
        code = r.get(code_col)
        label = r.get(label_col)
        if code is None or label is None:
            continue
        label_str = str(label).strip()
        code_str = str(code).strip()
        if label_str and code_str:
            mapping[label_str] = code_str
    return mapping

def match_all_rooms(roomlist_df: pd.DataFrame, matcher: ProductionRoomMatcher) -> pd.DataFrame:
    """Match all rooms in the room list dataframe using a prepared matcher"""
    results = []
    for idx, row in roomlist_df.iterrows():
        room_desc = row.get('Room Description') or row.get('Beschreibung') or row.get('Bezeichnung') or ''
        matched_code, matched_label, confidence, suggestion, review_needed = matcher.match_room(room_desc)
        result_row = row.to_dict()
        result_row['Matched Room Type'] = matched_code or ''
        result_row['Matched Label'] = matched_label
        result_row['Confidence'] = confidence
        result_row['Suggestion'] = suggestion
        result_row['Review Needed'] = review_needed
        result_row['Original Index'] = idx
        results.append(result_row)
    return pd.DataFrame(results)

def perform_matching(roomlist_df: pd.DataFrame, roomtype_df: pd.DataFrame) -> pd.DataFrame:
    """Main function to perform room matching.
    Builds matcher once from roomtype_df mapping and applies to all rooms.
    """
    config_manager = ConfigManager()
    config = MatcherConfig(config_manager)
    matcher = ProductionRoomMatcher(config)
    mapping = _build_mapping_from_roomtype_df(roomtype_df)
    if mapping:
        matcher.build_indexes(mapping)
    return match_all_rooms(roomlist_df, matcher)