#!/usr/bin/env python3
"""
Room Matching with DataFrame Output
Returns results as pandas DataFrame for further processing
"""

import sys
import os
from pathlib import Path

# Add the matching directory to the Python path
matching_dir = Path(__file__).parent / "matching"
sys.path.insert(0, str(matching_dir))

import pandas as pd
from room_matcher import ProductionRoomMatcher, MatcherConfig, read_mapping_lazy
from config_manager import ConfigManager

def run_matching_dataframe(mapping_file: str, data_file: str, config_file: str = None, no_llm: bool = False) -> pd.DataFrame:
    """
    Run room matching and return results as DataFrame
    
    Args:
        mapping_file: Path to room type mapping Excel file
        data_file: Path to room data Excel file  
        config_file: Path to configuration file (optional)
        no_llm: Disable LLM fallback for faster processing
        
    Returns:
        pandas DataFrame with matching results
    """
    # Load configuration
    config_manager = ConfigManager(config_file) if config_file else ConfigManager()
    config = MatcherConfig(config_manager)
    
    if no_llm:
        config.ENABLE_LLM_FALLBACK = False
        print("LLM fallback disabled for faster processing")
    
    try:
        # Read mapping data
        mapping_data = read_mapping_lazy(mapping_file, None, config)
        if not mapping_data:
            raise ValueError("No mapping data found in mapping file")
        
        # Initialize matcher
        matcher = ProductionRoomMatcher(config)
        matcher.build_indexes(mapping_data)
        
        # Process file to DataFrame
        from room_matcher import process_file_to_dataframe
        df = process_file_to_dataframe(data_file, matcher, None, config)
        
        print(f"SUCCESS: Successfully processed {len(df)} rooms")
        return df
        
    except Exception as e:
        print(f"ERROR: {e}")
        raise

def main():
    """Main entry point with command line arguments"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Room Matching with DataFrame Output")
    parser.add_argument("--map", default="../data/artificial_test_data/Raumtypen.xlsx", 
                       help="Path to room type mapping Excel file")
    parser.add_argument("--data", default="../data/artificial_test_data/Raumdaten.xlsx",
                       help="Path to room data Excel file")
    parser.add_argument("--config", help="Path to configuration file")
    parser.add_argument("--no-llm", action="store_true", 
                       help="Disable LLM fallback for faster processing")
    
    args = parser.parse_args()
    
    # Change to the matching directory for relative paths
    original_cwd = os.getcwd()
    os.chdir(matching_dir)
    
    try:
        # Run matching and get DataFrame
        df = run_matching_dataframe(
            mapping_file=args.map,
            data_file=args.data,
            config_file=args.config,
            no_llm=args.no_llm
        )
        
        # Display results
        print("\nMatching Results:")
        print(df.head(10))
        
        # Show summary statistics
        print(f"\nSummary:")
        print(f"Total rooms: {len(df)}")
        print(f"Matched rooms: {len(df[df['matched_room_type'].notna()])}")
        print(f"Match rate: {len(df[df['matched_room_type'].notna()]) / len(df) * 100:.1f}%")
        
        # Show confidence distribution
        if len(df) > 0:
            print(f"\nConfidence Distribution:")
            print(df['confidence'].describe())
        
        # Return the DataFrame for further processing
        return df
        
    finally:
        # Restore original working directory
        os.chdir(original_cwd)

if __name__ == "__main__":
    df = main()
    print(f"\nDataFrame ready for further processing!")
    print(f"DataFrame shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
