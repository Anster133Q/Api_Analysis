import os
import json
import logging
import pandas as pd
from typing import Dict, Any, List

logger = logging.getLogger("Storage")

DATA_DIR = "data"
RAW_FILE = os.path.join(DATA_DIR, "research_raw.json")
FINAL_CSV = os.path.join(DATA_DIR, "research_final.csv")
VERIFICATION_CSV = os.path.join(DATA_DIR, "verification.csv")
ANALYSIS_JSON = os.path.join(DATA_DIR, "analysis.json")

def initialize_directories():
    """Ensures directories exist."""
    os.makedirs(DATA_DIR, exist_ok=True)

def load_raw_research() -> Dict[str, Any]:
    """Loads raw research progress from research_raw.json."""
    initialize_directories()
    if not os.path.exists(RAW_FILE):
        return {}
    try:
        with open(RAW_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            logger.info(f"Loaded {len(data)} existing research records from {RAW_FILE}")
            return data
    except Exception as e:
        logger.error(f"Error loading {RAW_FILE}: {e}. Starting fresh.")
        return {}

def save_raw_record(app_id: int, record: Dict[str, Any]):
    """Saves a single raw record immediately for robust checkpointing."""
    initialize_directories()
    current = load_raw_research()
    current[str(app_id)] = record
    try:
        with open(RAW_FILE, "w", encoding="utf-8") as f:
            json.dump(current, f, indent=2, ensure_ascii=False)
        logger.info(f"Checkpoint saved: App {app_id} - {record['app']}")
    except Exception as e:
        logger.error(f"Failed to write raw checkpoint for app {app_id}: {e}")

def save_final_csv(records: List[Dict[str, Any]]):
    """Converts verified research records to research_final.csv."""
    initialize_directories()
    try:
        df = pd.DataFrame(records)
        # Convert auth_methods list to comma-separated string for CSV readability
        df['auth_methods'] = df['auth_methods'].apply(lambda x: ", ".join(x) if isinstance(x, list) else x)
        # Drop complex list structure from evidence to keep CSV clean (retaining URL references if helpful)
        df_csv = df.copy()
        df_csv['evidence_urls'] = df['evidence'].apply(lambda evs: "; ".join([e.get("url", "") for e in evs]) if isinstance(evs, list) else "")
        df_csv = df_csv.drop(columns=['evidence'], errors='ignore')
        
        df_csv.to_csv(FINAL_CSV, index=False, encoding="utf-8")
        logger.info(f"Saved final research results to {FINAL_CSV}")
    except Exception as e:
        logger.error(f"Failed to write final CSV: {e}")

def save_verification_results(verification_records: List[Dict[str, Any]]):
    """Saves claim verification outputs to verification.csv."""
    initialize_directories()
    try:
        df = pd.DataFrame(verification_records)
        df.to_csv(VERIFICATION_CSV, index=False, encoding="utf-8")
        logger.info(f"Saved verification log to {VERIFICATION_CSV}")
    except Exception as e:
        logger.error(f"Failed to write verification CSV: {e}")

def save_analysis_json(analysis_data: Dict[str, Any]):
    """Saves aggregate analysis stats to analysis.json."""
    initialize_directories()
    try:
        with open(ANALYSIS_JSON, "w", encoding="utf-8") as f:
            json.dump(analysis_data, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved aggregated pattern analysis to {ANALYSIS_JSON}")
    except Exception as e:
        logger.error(f"Failed to write analysis JSON: {e}")
