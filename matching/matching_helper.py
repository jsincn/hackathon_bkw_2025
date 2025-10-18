"""
Matching Helper for Streamlit Integration
Simplified version of ProductionRoomMatcher for web UI
"""
import pandas as pd
import re
from typing import Dict, List, Optional, Tuple, Set
from collections import defaultdict

# Import configuration manager
from matching.config_manager import ConfigManager

# Text normalization
UMLAUTS = {
    "ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss",
    "Ä": "Ae", "Ö": "Oe", "Ü": "Ue",
}

def normalize(s: str) -> str:
    """Normalize text for consistent matching"""
    if s is None:
        s = ""
    s = str(s).strip().lower()
    
    for k, v in UMLAUTS.items():
        s = s.replace(k, v)
    
    s = re.sub(r"[._,:;()\[\]{}]", " ", s)
    s = s.replace("-", " ").replace("/", " ").replace("\\", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s

def tokenize(s: str) -> List[str]:
    """Tokenize normalized text"""
    return normalize(s).split()

# Generic keyword buckets
BUCKETS = {
    "office": ["buero", "buro", "einzelbuero", "doppelbuero", "mehrpersonenbuero", "sekretariat", "verwaltung"],
    "meeting": ["besprech", "seminar", "konferenz", "meeting"],
    "social": ["aufenthalt", "sozialraum", "cafeteria", "kantine", "foyer"],
    "traffic": ["flur", "korridor", "gang", "verkehrsflaeche"],
    "kitchen": ["teekueche", "pantry", "kitchen"],
    "wc": ["wc", "toilette", "toilet"],
    "lab": ["labor", "reinraum", "laboratory"],
    "tech": ["technik", "elt", "hausanschluss", "server"],
}

class StreamlitRoomMatcher:
    """Simplified room matcher for Streamlit"""
    
    def __init__(self):
        self.config_manager = ConfigManager()
        self.normalized_mapping: Dict[str, str] = {}
        self.original_mapping: Dict[str, str] = {}
        self.token_index: Dict[str, Set[str]] = defaultdict(set)
        
    def build_indexes(self, roomtype_df: pd.DataFrame):
        """Build indexes from room type dataframe"""
        self.normalized_mapping = {}
        self.original_mapping = {}
        
        # Extract mapping from room type dataframe
        if 'Number' in roomtype_df.columns and 'Description' in roomtype_df.columns:
            for _, row in roomtype_df.iterrows():
                number = str(row['Number']).strip()
                description = str(row['Description']).strip()
                
                if number and description:
                    self.original_mapping[description] = number
                    norm_desc = normalize(description)
                    self.normalized_mapping[norm_desc] = number
                    
                    # Build token index
                    for token in norm_desc.split():
                        self.token_index[token].add(norm_desc)
    
    def match_room(self, description: str) -> Tuple[Optional[str], str, float, str, bool]:
        """Match a single room description"""
        if not description or not str(description).strip():
            return None, "", 0.0, "Empty description", False
        
        norm_desc = normalize(str(description))
        
        # Stage 1: Exact match
        if norm_desc in self.normalized_mapping:
            confidence = 1.0
            suggestion = self.config_manager.get_suggestion(description, self.normalized_mapping[norm_desc], confidence)
            review_needed = self.config_manager.should_review(confidence)
            return self.normalized_mapping[norm_desc], norm_desc, confidence, suggestion, review_needed
        
        # Stage 2: Contains match
        for label, code in self.normalized_mapping.items():
            if norm_desc in label or label in norm_desc:
                confidence = 0.95
                suggestion = self.config_manager.get_suggestion(description, code, confidence)
                review_needed = self.config_manager.should_review(confidence)
                return code, label, confidence, suggestion, review_needed
        
        # Stage 3: Bucket match
        tokens = tokenize(description)
        for bucket, keywords in BUCKETS.items():
            if any(keyword in token for token in tokens for keyword in keywords):
                # Find best match in this bucket
                for label, code in self.normalized_mapping.items():
                    if any(keyword in label for keyword in keywords):
                        confidence = 0.7
                        suggestion = self.config_manager.get_suggestion(description, code, confidence)
                        review_needed = self.config_manager.should_review(confidence)
                        return code, label, confidence, suggestion, review_needed
        
        # No match found
        return None, "", 0.0, "No match found", True
    
    def match_all_rooms(self, roomlist_df: pd.DataFrame) -> pd.DataFrame:
        """Match all rooms in the room list dataframe"""
        results = []
        
        for idx, row in roomlist_df.iterrows():
            room_desc = row.get('Room Description', '')
            
            matched_code, matched_label, confidence, suggestion, review_needed = self.match_room(room_desc)
            
            result_row = row.to_dict()
            result_row['Matched Room Type'] = matched_code if matched_code else ''
            result_row['Matched Label'] = matched_label
            result_row['Confidence'] = confidence
            result_row['Suggestion'] = suggestion
            result_row['Review Needed'] = review_needed
            result_row['Original Index'] = idx
            
            results.append(result_row)
        
        return pd.DataFrame(results)

def perform_matching(roomlist_df: pd.DataFrame, roomtype_df: pd.DataFrame) -> pd.DataFrame:
    """Main function to perform room matching"""
    matcher = StreamlitRoomMatcher()
    matcher.build_indexes(roomtype_df)
    matched_df = matcher.match_all_rooms(roomlist_df)
    return matched_df