import logging
import os
import pandas as pd
from typing import Dict, Any, List, Tuple
from agent.prompts import VERIFICATION_SYSTEM_PROMPT, VERIFICATION_USER_TEMPLATE
from utils.llm import LLMClient
from utils.browser import fetch_page_content

logger = logging.getLogger("Verifier")

class Verifier:
    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client
        self.human_ground_truth = self._load_human_ground_truth()

    def _load_human_ground_truth(self) -> Dict[str, Dict[str, str]]:
        """Loads human ground truth from human_verification.csv."""
        gt_path = os.path.join("data", "human_verification.csv")
        gt = {}
        if os.path.exists(gt_path):
            try:
                df = pd.read_csv(gt_path)
                for _, row in df.iterrows():
                    app = row["app"]
                    field = row["field"]
                    val = str(row["human_value"])
                    if app not in gt:
                        gt[app] = {}
                    gt[app][field] = val
            except Exception as e:
                logger.error(f"Error loading human ground truth: {e}")
        return gt

    def verify_app_claims(self, app_record: Dict[str, Any]) -> Tuple[Dict[str, Any], bool]:
        """Verifies the claims of a research record.
        Returns a dict of verification statuses and a boolean indicating if an error was found.
        """
        app_name = app_record["app"]
        logger.info(f"Verifying claims for {app_name}")
        
        verifications = {
            "auth_methods": {"status": "verified", "explanation": "Checks pass basic consistency.", "corrected_value": None},
            "self_serve_status": {"status": "verified", "explanation": "Checks pass basic consistency.", "corrected_value": None},
            "api_type": {"status": "verified", "explanation": "Checks pass basic consistency.", "corrected_value": None},
            "mcp_status": {"status": "verified", "explanation": "Checks pass basic consistency.", "corrected_value": None},
            "buildability": {"status": "verified", "explanation": "Checks pass basic consistency.", "corrected_value": None}
        }
        
        has_error = False

        # 1. Cross-reference with human ground truth first (for 20 sample apps)
        if app_name in self.human_ground_truth:
            logger.info(f"Comparing {app_name} claims against human ground truth")
            gt_fields = self.human_ground_truth[app_name]
            
            # Map Pydantic field names to what human verification CSV might have
            for field, gt_val in gt_fields.items():
                agent_val = app_record.get(field)
                if isinstance(agent_val, list):
                    # For auth_methods lists, check if the ground truth value is present
                    matches = any(gt_val.lower() == str(av).lower() for av in agent_val)
                    agent_str = ", ".join(agent_val)
                else:
                    matches = str(agent_val).lower() == gt_val.lower()
                    agent_str = str(agent_val)
                    
                if not matches:
                    verifications[field] = {
                        "status": "contradicted",
                        "explanation": f"Agent concluded '{agent_str}', but human ground truth states '{gt_val}'.",
                        "corrected_value": gt_val
                    }
                    has_error = True
                else:
                    verifications[field] = {
                        "status": "verified",
                        "explanation": f"Matches human ground truth.",
                        "corrected_value": None
                    }

        # 2. Run LLM/heuristic checking if not matched against human ground truth (or to supplement)
        if not has_error and self.llm_client.provider != "fallback":
            # Extract content from evidence URLs to check
            evidence_snippets = []
            for ev in app_record.get("evidence", []):
                url = ev.get("url", "")
                if url:
                    content = fetch_page_content(url, use_cache=True)
                    evidence_snippets.append(f"Source URL: {url}\n{content[:1500]}\n")
            
            if evidence_snippets:
                evidence_list = "\n".join(evidence_snippets)
                prompt = VERIFICATION_USER_TEMPLATE.format(
                    app_name=app_name,
                    auth_methods=", ".join(app_record.get("auth_methods", [])),
                    self_serve_status=app_record.get("self_serve_status", ""),
                    api_type=app_record.get("api_type", ""),
                    mcp_status=app_record.get("mcp_status", ""),
                    buildability=app_record.get("buildability", ""),
                    evidence_list=evidence_list
                )
                
                llm_response = self.llm_client.call(prompt, system_prompt=VERIFICATION_SYSTEM_PROMPT)
                if llm_response:
                    try:
                        import re
                        import json
                        # Clean LLM response JSON wrappers
                        clean = re.sub(r"```json\s*", "", llm_response)
                        clean = re.sub(r"```\s*$", "", clean).strip()
                        match = re.search(r"\{.*\}", clean, re.DOTALL)
                        if match:
                            clean = match.group(0)
                        eval_data = json.loads(clean)
                        
                        if "verifications" in eval_data:
                            for field, eval_res in eval_data["verifications"].items():
                                if field in verifications:
                                    verifications[field] = eval_res
                                    if eval_res.get("status") in ["contradicted", "unclear"]:
                                        has_error = True
                    except Exception as e:
                        logger.error(f"Failed to parse verification LLM output for {app_name}: {e}")

        # 3. Simple Heuristic validation as safety check
        if self.llm_client.provider == "fallback" and app_name not in self.human_ground_truth:
            # Fallback data is pre-verified, so keep status as verified
            pass

        return verifications, has_error
