#!/usr/bin/env python3
"""
Production-Ready Room Matcher
General-purpose room type matching with LLM fallback
"""
import argparse
import re
import logging
import os
from typing import Dict, List, Optional, Tuple, Set
from collections import defaultdict

from openpyxl import load_workbook
import pandas as pd

# Optional better fuzzy matching
try:
    from rapidfuzz import fuzz, process
    RAPIDFUZZ = True
except ImportError:
    import difflib
    RAPIDFUZZ = False

# Optional LLM fallback
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import requests
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

LLM_AVAILABLE = OPENAI_AVAILABLE or OLLAMA_AVAILABLE

# Import our configuration manager
from config_manager import ConfigManager

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ------------------ Configuration ------------------
class MatcherConfig:
    """Configuration for the production room matcher"""
    
    def __init__(self, config_manager: Optional[ConfigManager] = None):
        self.config_manager = config_manager or ConfigManager()
        
        # File positions (can be overridden by config)
        self.MAPPING_START_ROW: int = 9
        self.DATA_HEADER_ROW: int = 11
        self.DATA_START_ROW: int = 10  # First room description is at row 10
        
        # Matching thresholds (from config manager)
        self.EXACT_MATCH_THRESHOLD: float = 1.0
        self.CONTAINS_MATCH_THRESHOLD: float = 0.9
        self.HEURISTIC_MATCH_THRESHOLD: float = self.config_manager.get_confidence_threshold("low")
        self.FUZZY_MATCH_THRESHOLD: float = self.config_manager.get_confidence_threshold("medium")
        self.LLM_FALLBACK_THRESHOLD: float = self.config_manager.get_confidence_threshold("min_acceptable")
        
        # Performance limits
        self.MAX_ROWS: int = 100000
        self.BATCH_SIZE: int = 1000
        
        # LLM settings
        self.LLM_PROVIDER: str = "ollama"  # "openai" or "ollama"
        self.LLM_MODEL: str = "gemma3:4b"  # Gemma 3 4B model (multimodal, 128K context)
        self.LLM_TEMPERATURE: float = 0.0
        self.LLM_MAX_TOKENS: int = 10
        self.OLLAMA_URL: str = "http://localhost:11434"
        
        # LLM settings
        self.ENABLE_LLM_FALLBACK: bool = self.config_manager.is_llm_fallback_enabled()

# ------------------ Text normalization ------------------
UMLAUTS = {
    "ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss",
    "Ä": "Ae", "Ö": "Oe", "Ü": "Ue",
}

def normalize(s: str) -> str:
    """Normalize text for consistent matching"""
    if s is None:
        s = ""
    s = str(s).strip().lower()
    
    # Replace umlauts
    for k, v in UMLAUTS.items():
        s = s.replace(k, v)
    
    # Remove punctuation and unify separators
    s = re.sub(r"[._,:;()\[\]{}]", " ", s)
    s = s.replace("-", " ").replace("/", " ").replace("\\", " ")
    
    # Collapse whitespace
    s = re.sub(r"\s+", " ", s).strip()
    return s

def tokenize(s: str) -> List[str]:
    """Tokenize normalized text"""
    return normalize(s).split()

# ------------------ Generic keyword buckets ------------------
BUCKETS = {
    "office": ["buero", "buro", "einzelbuero", "doppelbuero", "mehrpersonenbuero", "sekretariat", "verwaltung", "gruppenleitung", "wiss", "doktorand", "azubi", "techniker", "zba", "office", "desk", "workplace"],
    "meeting": ["besprech", "seminar", "konferenz", "meeting", "raum ohne festes gestuehl", "conference", "boardroom"],
    "social": ["aufenthalt", "sozialraum", "gemeinschaftsraum", "wartebereich", "empfangsbereich", "cafeteria", "kantine", "foyer", "diele", "lounge", "break", "social"],
    "traffic": ["flur", "korridor", "gang", "verkehrsflaeche", "mediengang", "zvb", "corridor", "hallway", "passage"],
    "foyer": ["foyer", "diele", "windfang", "eingang", "entrance", "lobby"],
    "kitchen": ["teekueche", "pantry", "teekuche", "kitchen", "cafe"],
    "wc": ["wc", "toilette", "toilet", "restroom", "bathroom", "wc-h", "wc-d", "wcs"],
    "wc_disabled": ["beh", "barrierefrei", "disabled", "accessible", "wc-beh", "wcs beh", "wc beh"],
    "shower": ["dusche", "du", "shower", "du."],
    "changing": ["umkleide", "changing", "locker"],
    "cleaning": ["putz", "reinigung", "cleaning", "janitor"],
    "storage": ["lager", "archiv", "poststelle", "post", "packraum", "vorrat", "storage", "warehouse", "archive"],
    "server": ["server", "rz", "edv", "it", "datacenter", "computer"],
    "printer": ["drucker", "kopierer", "printer", "copier"],
    "stairs": ["treppe", "treppenhaus", "trh", "stair", "staircase"],
    "elevator": ["aufzug", "lift", "elevator"],
    "shaft": ["schacht", "steigschacht", "plenum", "aufzugueberfahrt", "shaft", "duct"],
    "lab": ["labor", "reinraum", "sub", "sub fab", "laboratory", "cleanroom"],
    "workshop": ["werkstatt", "workshop", "garage"],
    "tech": ["technik", "elt", "hausanschluss", "fernwaerme", "sprinkler", "sanitaer zentrale", "ms", "trafo", "bma", "bos", "glt", "usv", "rlt", "druckluft", "hzg", "klt", "nshv", "mshv", "medientechnik", "ha", "technical", "utility", "mechanical", "electrical", "fernwärme", "fernwaerme", "übergabe", "uebergabe", "redundant", "redundant it", "server", "serverraum", "serverraeume", "edv", "edv-1", "edv-2", "rz", "rz 1", "rz 2", "ve-", "reinswasser", "reinswasser-anlage", "druckluft zentrale", "heiz", "kälte", "kaelte", "zentrale", "it-raum", "schaltraum", "trafobox", "notstromaggregat", "nsv asv", "nsv esv", "rlt labor büro", "rlt labor buero", "rlt reinraum", "heiz -kälte zentrale"],
    "outdoor": ["aussen", "anlieferung", "rampe", "outdoor", "external", "delivery", "ramp"],
    "cowork": ["flex work", "cowork", "co working", "open space", "social area", "coworking", "flexible"],
}

BUCKET_TO_A_HINTS = {
    "office": ["buero", "raeume", "nutzung", "office", "desk"],
    "meeting": ["besprech", "verkauf", "seminar", "conference", "meeting"],
    "social": ["aufenthalt", "cafeteria", "sozial", "gemeinschaft", "pausenraum", "warte", "empfang", "lounge"],
    "traffic": ["verkehr", "flur", "technische flure", "corridor"],
    "foyer": ["foyer", "diele", "windfang", "entrance"],
    "kitchen": ["teekueche", "kueche", "kitchen"],
    "wc": ["wcs", "wc", "wc's", "toilet"],
    "wc_disabled": ["wcs beh", "beh wc's", "beh", "beh.", "beh wc", "wc beh", "disabled"],
    "shower": ["dusche", "duschen", "shower"],
    "changing": ["umkleide", "changing"],
    "cleaning": ["putz", "cleaning"],
    "storage": ["lager", "muell", "storage"],
    "server": ["server", "it"],
    "printer": ["drucker", "kopier", "printer"],
    "stairs": ["treppen", "stair"],
    "elevator": ["aufzug", "elevator"],
    "shaft": ["schacht", "plenum", "shaft"],
    "lab": ["labor", "reinraum", "subfab", "plenum", "laboratory"],
    "workshop": ["werkstatt", "werkstaetten", "workshop"],
    "tech": ["technik", "technikraeume", "hausanschluss", "anschluss", "server", "it", "technical", "elt", "rlt", "schacht", "schächte"],
    "outdoor": ["aussen", "außen", "aussenbereich", "außenbereich", "outdoor"],
    "cowork": ["co work", "flex", "coworking"],
}

# ------------------ Production Matcher Class ------------------
class ProductionRoomMatcher:
    """Production-ready room matcher with LLM fallback"""
    
    def __init__(self, config: MatcherConfig = None):
        self.config = config or MatcherConfig()
        self.config_manager = self.config.config_manager
        self.normalized_mapping: Dict[str, str] = {}
        self.original_mapping: Dict[str, str] = {}
        self.token_index: Dict[str, Set[str]] = defaultdict(set)
        self.bucket_candidates: Dict[str, List[str]] = {}
        
    def build_indexes(self, mapping_data: Dict[str, str]):
        """Build all indexes for fast lookups"""
        logger.info("Building indexes for fast matching...")
        
        self.normalized_mapping = {}
        self.original_mapping = mapping_data.copy()
        
        for original_label, code in mapping_data.items():
            norm_label = normalize(original_label)
            self.normalized_mapping[norm_label] = code
            
            # Build token index
            for token in norm_label.split():
                self.token_index[token].add(norm_label)
        
        # Pre-compute bucket candidates
        self._build_bucket_candidates()
        
        logger.info(f"Indexed {len(self.normalized_mapping)} labels with {len(self.token_index)} unique tokens")
    
    def _build_bucket_candidates(self):
        """Pre-compute candidates for each bucket"""
        for bucket, hints in BUCKET_TO_A_HINTS.items():
            candidates = []
            for label in self.normalized_mapping.keys():
                for hint in hints:
                    # For WC buckets, use exact matching to avoid conflicts
                    if bucket in ['wc', 'wc_disabled']:
                        if hint == label:
                            candidates.append(label)
                            break
                    else:
                        if hint in label:
                            candidates.append(label)
                            break
            self.bucket_candidates[bucket] = list(set(candidates))
    
    def match_room(self, description: str) -> Tuple[Optional[str], str, float, str, bool]:
        """Multi-stage matching with LLM fallback and learning"""
        if not description or not str(description).strip():
            return None, "", 0.0, "Empty description", False
            
        norm_desc = normalize(str(description))
        tokens = tokenize(description)
        
        # Check custom rules from configuration
        custom_rules = self.config_manager.get_custom_rules()
        exact_matches = custom_rules.get("exact_matches", {})
        
        if norm_desc in exact_matches:
            rule = exact_matches[norm_desc]
            return rule["replacement"], norm_desc, rule["confidence"], "Custom rule", False
        
        # Stage 1: Exact match (fastest)
        if norm_desc in self.normalized_mapping:
            confidence = self.config.EXACT_MATCH_THRESHOLD
            suggestion = self.config_manager.get_suggestion(description, self.normalized_mapping[norm_desc], confidence)
            review_needed = self.config_manager.should_review(confidence)
            return self.normalized_mapping[norm_desc], norm_desc, confidence, suggestion, review_needed
        
        # Stage 2: Contains match (fast)
        contains_match = self._contains_match(norm_desc)
        if contains_match[2] >= self.config.CONTAINS_MATCH_THRESHOLD:
            suggestion = self.config_manager.get_suggestion(description, contains_match[0], contains_match[2])
            review_needed = self.config_manager.should_review(contains_match[2])
            return contains_match[0], contains_match[1], contains_match[2], suggestion, review_needed
        
        # Stage 3: Bucket-based heuristic match
        bucket_match = self._bucket_match(norm_desc, tokens)
        if bucket_match[2] >= self.config.HEURISTIC_MATCH_THRESHOLD:
            suggestion = self.config_manager.get_suggestion(description, bucket_match[0], bucket_match[2])
            review_needed = self.config_manager.should_review(bucket_match[2])
            return bucket_match[0], bucket_match[1], bucket_match[2], suggestion, review_needed
        
        # Stage 4: Fuzzy match
        fuzzy_match = self._fuzzy_match(norm_desc)
        if fuzzy_match[2] >= self.config.FUZZY_MATCH_THRESHOLD:
            suggestion = self.config_manager.get_suggestion(description, fuzzy_match[0], fuzzy_match[2])
            review_needed = self.config_manager.should_review(fuzzy_match[2])
            return fuzzy_match[0], fuzzy_match[1], fuzzy_match[2], suggestion, review_needed
        
        # Stage 5: LLM fallback (if available and score is low)
        if self.config.ENABLE_LLM_FALLBACK and LLM_AVAILABLE and fuzzy_match[2] < self.config.LLM_FALLBACK_THRESHOLD:
            llm_match = self._llm_fallback(description)
            if llm_match[0]:
                suggestion = self.config_manager.get_suggestion(description, llm_match[0], llm_match[2])
                review_needed = self.config_manager.should_review(llm_match[2])
                return llm_match[0], llm_match[1], llm_match[2], suggestion, review_needed
        
        # Return empty if no good match found
        return None, "", 0.0, "No match found", True
    
    def _contains_match(self, norm_desc: str) -> Tuple[Optional[str], str, float]:
        """Fast contains matching using indexes"""
        candidates = set()
        
        # Find labels that contain this description or vice versa
        for label in self.normalized_mapping.keys():
            if norm_desc in label or label in norm_desc:
                candidates.add(label)
        
        if not candidates:
            return None, "", 0.0
        
        # Return the shortest (most general) match to avoid overly specific matches
        # This ensures "WC" matches "wcs" instead of "wcs beh"
        best_match = min(candidates, key=len)
        return self.normalized_mapping[best_match], best_match, 0.95
    
    def _bucket_match(self, norm_desc: str, tokens: List[str]) -> Tuple[Optional[str], str, float]:
        """Bucket-based heuristic matching - returns the best match across all buckets"""
        all_matches = []
        
        for bucket, keywords in BUCKETS.items():
            # Check if any token matches any keyword
            if any(keyword in token for token in tokens for keyword in keywords):
                candidates = self.bucket_candidates.get(bucket, [])
                if candidates:
                    best_match, score = self._fuzzy_best(norm_desc, candidates)
                    if best_match and score >= self.config.HEURISTIC_MATCH_THRESHOLD:
                        all_matches.append((self.normalized_mapping[best_match], best_match, max(self.config.HEURISTIC_MATCH_THRESHOLD, score), bucket))
            
            # Also check if the full normalized description contains any keyword
            if any(keyword in norm_desc for keyword in keywords):
                candidates = self.bucket_candidates.get(bucket, [])
                if candidates:
                    best_match, score = self._fuzzy_best(norm_desc, candidates)
                    if best_match and score >= self.config.HEURISTIC_MATCH_THRESHOLD:
                        all_matches.append((self.normalized_mapping[best_match], best_match, max(self.config.HEURISTIC_MATCH_THRESHOLD, score), bucket))
        
        if not all_matches:
            return None, "", 0.0
        
        # Return the match with the highest score
        best_match = max(all_matches, key=lambda x: x[2])
        return best_match[0], best_match[1], best_match[2]
    
    def _fuzzy_match(self, norm_desc: str) -> Tuple[Optional[str], str, float]:
        """Fuzzy matching against all labels"""
        all_labels = list(self.normalized_mapping.keys())
        best_match, score = self._fuzzy_best(norm_desc, all_labels)
        
        if best_match and score >= self.config.FUZZY_MATCH_THRESHOLD:
            return self.normalized_mapping[best_match], best_match, score * 0.9
        
        return None, "", 0.0
    
    def _fuzzy_best(self, query: str, candidates: List[str]) -> Tuple[Optional[str], float]:
        """Optimized fuzzy matching with multiple strategies"""
        if not candidates:
            return None, 0.0
        
        if RAPIDFUZZ:
            strategies = [
                (fuzz.ratio, 1.0),
                (fuzz.partial_ratio, 0.9),
                (fuzz.token_sort_ratio, 0.8),
                (fuzz.token_set_ratio, 0.7),
            ]
            
            best_match = None
            best_score = 0.0
            
            for scorer, weight in strategies:
                result = process.extractOne(query, candidates, scorer=scorer)
                if result:
                    score = (result[1] / 100.0) * weight
                    if score > best_score:
                        best_match = result[0]
                        best_score = score
            
            return best_match, best_score
        else:
            best_match = None
            best_score = 0.0
            
            for candidate in candidates:
                score = difflib.SequenceMatcher(None, query, candidate).ratio()
                if score > best_score:
                    best_match = candidate
                    best_score = score
            
            return best_match, best_score
    
    def _llm_fallback(self, description: str) -> Tuple[Optional[str], str, float]:
        """LLM fallback for unmatched cases"""
        if not LLM_AVAILABLE:
            return None, "", 0.0
        
        # Build mapping context
        mapping_context = "\n".join([f"{code}: {label}" for label, code in self.original_mapping.items()])
        
        prompt = f"""You are a room type classifier. Given a room description, return the most appropriate room type code from the mapping below.

Room Type Mapping:
{mapping_context}

Room Description: "{description}"

Return only the numeric code (e.g., "5") or "EMPTY" if no good match exists. Do not explain."""

        try:
            if self.config.LLM_PROVIDER == "ollama" and OLLAMA_AVAILABLE:
                return self._ollama_fallback(prompt, description)
            elif self.config.LLM_PROVIDER == "openai" and OPENAI_AVAILABLE:
                return self._openai_fallback(prompt, description)
            else:
                logger.warning(f"LLM provider {self.config.LLM_PROVIDER} not available")
                return None, "", 0.0
                
        except Exception as e:
            logger.warning(f"LLM fallback failed: {e}")
            return None, "", 0.0
    
    def _openai_fallback(self, prompt: str, description: str) -> Tuple[Optional[str], str, float]:
        """OpenAI fallback implementation"""
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            logger.warning("OpenAI API key not found")
            return None, "", 0.0
        
        openai.api_key = api_key
        
        response = openai.ChatCompletion.create(
            model=self.config.LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=self.config.LLM_TEMPERATURE,
            max_tokens=self.config.LLM_MAX_TOKENS
        )
        
        result = response.choices[0].message.content.strip()
        return self._validate_llm_result(result, description)
    
    def _ollama_fallback(self, prompt: str, description: str) -> Tuple[Optional[str], str, float]:
        """Ollama fallback implementation"""
        try:
            response = requests.post(
                f"{self.config.OLLAMA_URL}/api/generate",
                json={
                    "model": self.config.LLM_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": self.config.LLM_TEMPERATURE,
                        "num_predict": self.config.LLM_MAX_TOKENS
                    }
                },
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()["response"].strip()
            return self._validate_llm_result(result, description)
            
        except Exception as e:
            logger.warning(f"Ollama fallback failed: {e}")
            return None, "", 0.0
    
    def _validate_llm_result(self, result: str, description: str) -> Tuple[Optional[str], str, float]:
        """Validate and process LLM result"""
        # Clean up result
        result = result.strip()
        
        # Check for empty result
        if result.upper() in ["EMPTY", "NONE", "N/A", ""]:
            return None, "", 0.0
        
        # Extract numeric code
        import re
        numbers = re.findall(r'\d+', result)
        if numbers:
            code = numbers[0]
            # Check if result is a valid code
            if code in [str(code_val) for code_val in self.original_mapping.values()]:
                return code, f"LLM: {description}", 0.8
        
        return None, "", 0.0

# ------------------ File Operations ------------------
def read_mapping_lazy(file_path: str, sheet_name: Optional[str], config: MatcherConfig) -> Dict[str, str]:
    """Read mapping data with lazy loading and memory efficiency"""
    logger.info(f"Reading mapping from {file_path}")
    
    try:
        wb = load_workbook(file_path, data_only=True, read_only=True)
        ws = wb[sheet_name] if sheet_name else wb.active
        
        mapping = {}
        row = config.MAPPING_START_ROW
        
        while row <= config.MAX_ROWS:
            num_cell = ws[f"A{row}"]
            label_cell = ws[f"B{row}"]
            
            num = num_cell.value
            label = label_cell.value
            
            # Stop if both cells are empty
            if (num is None or str(num).strip() == "") and (label is None or str(label).strip() == ""):
                break
            
            if num is not None and label is not None and str(label).strip() != "":
                mapping[str(label).strip()] = str(num).strip()
            
            row += 1
        
        wb.close()
        logger.info(f"Loaded {len(mapping)} mapping entries")
        return mapping
        
    except Exception as e:
        logger.error(f"Error reading mapping file: {e}")
        raise

def process_file_to_dataframe(input_path: str, matcher: ProductionRoomMatcher, 
                            sheet_name: Optional[str], config: MatcherConfig) -> pd.DataFrame:
    """Process file and return results as pandas DataFrame"""
    logger.info(f"Processing file to DataFrame: {input_path}")
    
    try:
        # Read input file
        wb_in = load_workbook(input_path, read_only=True)
        ws_in = wb_in[sheet_name] if sheet_name else wb_in.active
        
        # Prepare results list
        results = []
        
        # Process each row
        for row in range(config.DATA_START_ROW, ws_in.max_row + 1):
            # Get room description from column F
            desc_cell = ws_in[f"F{row}"]
            description = desc_cell.value if desc_cell.value else ""
            
            if not description or not str(description).strip():
                continue
            
            # Match the room
            result_code, matched_label, confidence, suggestion, review_needed = matcher.match_room(description)
            
            # Add to results
            results.append({
                'row': row,
                'room_description': description,
                'matched_room_type': result_code,
                'matched_label': matched_label,
                'confidence': confidence,
                'suggestion': suggestion,
                'review_needed': review_needed
            })
        
        wb_in.close()
        
        # Create DataFrame
        df = pd.DataFrame(results)
        logger.info(f"Successfully processed {len(df)} rows to DataFrame")
        
        return df
        
    except Exception as e:
        logger.error(f"Error processing file to DataFrame: {e}")
        raise


def process_file_production(input_path: str, output_path: str, matcher: ProductionRoomMatcher, 
                          sheet_name: Optional[str], config: MatcherConfig) -> int:
    """Process file with production-ready approach"""
    logger.info(f"Processing file: {input_path}")
    
    try:
        # Read input file
        wb_in = load_workbook(input_path, read_only=True)
        ws_in = wb_in[sheet_name] if sheet_name else wb_in.active
        
        # Create output file
        wb_out = load_workbook(input_path)
        ws_out = wb_out[sheet_name] if sheet_name else wb_out.active
        
        # Set headers if empty
        headers = {
            f"G{config.DATA_HEADER_ROW}": "Nummer Raumtyp",
            f"H{config.DATA_HEADER_ROW}": "Confidence",
            f"I{config.DATA_HEADER_ROW}": "Suggestion",
            f"J{config.DATA_HEADER_ROW}": "Review"
        }
        
        for cell, header in headers.items():
            if ws_out[cell].value in (None, ""):
                ws_out[cell].value = header
        
        # Process rows
        row = config.DATA_START_ROW
        processed_count = 0
        matched_count = 0
        
        while row <= config.MAX_ROWS:
            desc_cell = ws_in[f"F{row}"]  # Column F (6th column, 0-indexed as 5)
            desc = desc_cell.value
            
            if desc is None or str(desc).strip() == "":
                break
            
            # Match room
            result_code, matched_label, confidence, suggestion, review_needed = matcher.match_room(str(desc))
            
            # Write result (empty if no match) - right next to room description in column G
            if result_code:
                ws_out[f"G{row}"].value = result_code
                matched_count += 1
                
                # Add confidence and suggestion if enabled
                if config.config_manager.config.get("output", {}).get("include_confidence", True):
                    ws_out[f"H{row}"].value = f"{confidence:.2f}"
                if config.config_manager.config.get("output", {}).get("include_suggestions", True):
                    ws_out[f"I{row}"].value = suggestion
                if config.config_manager.config.get("output", {}).get("mark_review_needed", True) and review_needed:
                    ws_out[f"J{row}"].value = "REVIEW"
            else:
                ws_out[f"G{row}"].value = ""  # Empty instead of "NA"
            
            processed_count += 1
            row += 1
            
            # Log progress for large files
            if processed_count % config.BATCH_SIZE == 0:
                logger.info(f"Processed {processed_count} rows... ({matched_count} matched)")
        
        # Save output
        wb_in.close()
        wb_out.save(output_path)
        wb_out.close()
        
        match_rate = (matched_count / processed_count * 100) if processed_count > 0 else 0
        logger.info(f"Successfully processed {processed_count} rows ({matched_count} matched, {match_rate:.1f}%)")
        return processed_count
        
    except Exception as e:
        logger.error(f"Error processing file: {e}")
        raise

# ------------------ Main Function ------------------
def main():
    parser = argparse.ArgumentParser(description="Production Room Matcher - General-purpose room type matching with LLM fallback")
    parser.add_argument("--map", required=True, help="Path to File A (mapping)")
    parser.add_argument("--data", required=True, help="Path to File B (to update)")
    parser.add_argument("--sheet-a", default=None, help="Worksheet name in File A (default active)")
    parser.add_argument("--sheet-b", default=None, help="Worksheet name in File B (default active)")
    parser.add_argument("--inplace", action="store_true", help="Overwrite File B in-place")
    parser.add_argument("--out", default=None, help="Output path (ignored if --inplace)")
    parser.add_argument("--config", default="project_config.json", help="Path to config file (default: project_config.json)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    parser.add_argument("--use-llm", action="store_true", help="Enable LLM fallback")
    parser.add_argument("--no-llm", action="store_true", help="Disable LLM fallback for faster processing")
    parser.add_argument("--llm-provider", choices=["openai", "ollama"], default="ollama", help="LLM provider (default: ollama)")
    parser.add_argument("--llm-model", default="gemma3:4b", help="LLM model name (default: gemma3:4b)")
    parser.add_argument("--ollama-url", default="http://localhost:11434", help="Ollama server URL (default: http://localhost:11434)")
    parser.add_argument("--threshold", type=float, default=0.6, help="Fuzzy matching threshold (default: 0.6)")
    
    args = parser.parse_args()
    
    # Configure logging
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Load configuration
    config_manager = ConfigManager(args.config) if args.config else ConfigManager()
    config = MatcherConfig(config_manager)
    config.FUZZY_MATCH_THRESHOLD = args.threshold
    config.LLM_PROVIDER = args.llm_provider
    config.LLM_MODEL = args.llm_model
    config.OLLAMA_URL = args.ollama_url
    
    # Disable LLM if --no-llm flag is used
    if args.no_llm:
        config.ENABLE_LLM_FALLBACK = False
        logger.info("LLM fallback disabled for faster processing")
    
    if args.config:
        # TODO: Implement config file loading
        pass
    
    try:
        # Read mapping data
        mapping_data = read_mapping_lazy(args.map, args.sheet_a, config)
        if not mapping_data:
            logger.error("No mapping data found in File A")
            return 1
        
        # Initialize matcher
        matcher = ProductionRoomMatcher(config)
        matcher.build_indexes(mapping_data)
        
        # Determine output path
        if args.inplace:
            output_path = args.data
        else:
            output_path = args.out or args.data.replace(".xlsx", "_matched.xlsx")
        
        # Process file
        processed_count = process_file_production(
            args.data, output_path, matcher, args.sheet_b, config
        )
        
        print(f"[OK] Successfully processed {processed_count} rows")
        print(f"[OK] Output saved to: {output_path}")
        return 0
        
    except Exception as e:
        logger.error(f"Processing failed: {e}")
        return 1

if __name__ == "__main__":
    exit(main())
