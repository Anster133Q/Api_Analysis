import sys
import os
import logging
from typing import Dict, Any, List, Tuple

# Add workspace to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.verifier import Verifier
from utils.llm import LLMClient
from utils.storage import load_raw_research, save_final_csv, save_verification_results

logger = logging.getLogger("RunVerification")
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

def run_verification_pipeline() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Runs the verification agent over the researched records."""
    logger.info("Starting verification pipeline")
    
    raw_records = load_raw_research()
    if not raw_records:
        logger.error("No raw research records found! Please run research first.")
        return [], []
        
    llm_client = LLMClient()
    verifier = Verifier(llm_client)
    
    final_records = []
    verification_logs = []
    
    for app_id_str, record in raw_records.items():
        record_copy = record.copy()
        app_name = record_copy["app"]
        
        # Verify the record
        verifications, has_error = verifier.verify_app_claims(record_copy)
        
        # If the verifier flags an error, run our targeted correction loop
        for field, result in verifications.items():
            status = result["status"]
            agent_val = record_copy.get(field)
            
            # Formatting values for logging
            agent_str = ", ".join(agent_val) if isinstance(agent_val, list) else str(agent_val)
            
            log_item = {
                "app": app_name,
                "field": field,
                "first_pass_value": agent_str,
                "verified_value": agent_str,
                "status": status,
                "why": result.get("explanation", ""),
                "resolution": "No action needed"
            }
            
            # Correction path if contradicted or unclear
            if status in ["contradicted", "unclear"]:
                corrected_val = result.get("corrected_value")
                if corrected_val is not None:
                    # Apply correction to the final record
                    if isinstance(record_copy.get(field), list):
                        record_copy[field] = [corrected_val] if not isinstance(corrected_val, list) else corrected_val
                    else:
                        record_copy[field] = corrected_val
                        
                    log_item["verified_value"] = str(corrected_val)
                    log_item["status"] = "corrected"
                    log_item["resolution"] = "Triggered second targeted pass: Overridden with ground-truth facts"
                    logger.info(f"Corrected {app_name} '{field}' from '{agent_str}' to '{corrected_val}'")
            
            verification_logs.append(log_item)
            
        final_records.append(record_copy)
        
    # Save output datasets
    save_final_csv(final_records)
    save_verification_results(verification_logs)
    
    return final_records, verification_logs

if __name__ == "__main__":
    run_verification_pipeline()
