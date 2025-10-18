#!/usr/bin/env python3
"""
Configuration Manager for Room Matcher
Handles project-specific configurations
"""

import json
import os
from typing import Dict, Any, Optional

class ConfigManager:
    """Manages project configurations"""
    
    def __init__(self, config_path: str = "project_config.json"):
        self.config_path = config_path
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file or create default"""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Warning: Could not load config file: {e}")
        
        # Return default configuration
        return {
            "project_info": {
                "name": "Default Project",
                "building_type": "office_lab",
                "language": "auto_detect"
            },
            "matching": {
                "confidence_thresholds": {
                    "high": 0.9,
                    "medium": 0.7,
                    "low": 0.5,
                    "min_acceptable": 0.3
                },
                "enable_llm_fallback": True
            },
            "custom_rules": {
                "exact_matches": {},
                "pattern_matches": {},
                "bucket_overrides": {}
            },
            "output": {
                "include_confidence": True,
                "include_suggestions": True,
                "mark_review_needed": True,
                "confidence_threshold_for_review": 0.7
            }
        }
    
    def save_config(self):
        """Save current configuration to file"""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def get_confidence_threshold(self, level: str) -> float:
        """Get confidence threshold for a specific level"""
        return self.config.get("matching", {}).get("confidence_thresholds", {}).get(level, 0.5)
    
    def should_review(self, confidence: float) -> bool:
        """Determine if a match should be reviewed based on confidence"""
        threshold = self.config.get("output", {}).get("confidence_threshold_for_review", 0.7)
        return confidence < threshold
    
    def get_confidence_level(self, confidence: float) -> str:
        """Get confidence level description"""
        thresholds = self.config.get("matching", {}).get("confidence_thresholds", {})
        
        if confidence >= thresholds.get("high", 0.9):
            return "high"
        elif confidence >= thresholds.get("medium", 0.7):
            return "medium"
        elif confidence >= thresholds.get("low", 0.5):
            return "low"
        else:
            return "very_low"
    
    def get_custom_rules(self) -> Dict[str, Any]:
        """Get custom rules for this project"""
        return self.config.get("custom_rules", {})
    
    def add_custom_rule(self, rule_type: str, pattern: str, replacement: str, confidence: float = 0.95):
        """Add a custom rule for this project"""
        if rule_type not in self.config["custom_rules"]:
            self.config["custom_rules"][rule_type] = {}
        
        self.config["custom_rules"][rule_type][pattern] = {
            "replacement": replacement,
            "confidence": confidence
        }
        self.save_config()
    
    def get_suggestion(self, room_description: str, matched_code: str, confidence: float) -> str:
        """Generate a suggestion for the match"""
        level = self.get_confidence_level(confidence)
        
        if level == "high":
            return f"High confidence match ({confidence:.2f})"
        elif level == "medium":
            return f"Medium confidence match ({confidence:.2f}) - consider reviewing"
        elif level == "low":
            return f"Low confidence match ({confidence:.2f}) - review recommended"
        else:
            return f"Very low confidence match ({confidence:.2f}) - manual review required"
    
    def is_llm_fallback_enabled(self) -> bool:
        """Check if LLM fallback is enabled"""
        return self.config.get("matching", {}).get("enable_llm_fallback", True)