import re
import json
import logging
from typing import Dict, Any
from agent.schemas import ResearchResultSchema
from agent.prompts import RESEARCH_SYSTEM_PROMPT, RESEARCH_USER_TEMPLATE
from agent.fallback_data import FALLBACK_RECORDS
from utils.llm import LLMClient
from utils.web_search import run_web_search
from utils.browser import fetch_page_content
from utils.scoring import calculate_confidence_score, calculate_readiness_score, get_buildability_verdict

logger = logging.getLogger("Researcher")

class Researcher:
    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client

    def research_app(self, app_id: int, app_name: str, category: str, website: str, hint: str, force_fallback: bool = False) -> Dict[str, Any]:
        """Runs the research pipeline for a single application."""
        logger.info(f"Researching app: {app_name} (ID: {app_id})")
        
        # Check if fallback is requested or if LLM provider is fallback
        if force_fallback or self.llm_client.provider == "fallback":
            logger.info(f"Using deterministic fallback record for {app_name}")
            record = FALLBACK_RECORDS.get(app_id)
            if record:
                # Ensure the record is fully schema validated
                validated = ResearchResultSchema(**record)
                return validated.model_dump()
            else:
                logger.warning(f"No fallback record for app ID {app_id}, creating minimal empty record.")
                return self._create_empty_record(app_id, app_name, category, hint)
        
        # Run real web search & documentation research
        logger.info(f"Gathering web intelligence for {app_name}")
        search_queries = [
            f"{app_name} API documentation",
            f"{app_name} developer authentication oauth",
            f"{app_name} Model Context Protocol MCP"
        ]
        
        search_hits = []
        for query in search_queries:
            hits = run_web_search(query, max_results=2)
            search_hits.extend(hits)
            
        # De-duplicate search hits by URL
        seen_urls = set()
        unique_hits = []
        for hit in search_hits:
            url = hit.get("href", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_hits.append(hit)
                
        # Fetch and compile the text content of the top documentation pages (up to 3 pages)
        compiled_docs = []
        for hit in unique_hits[:3]:
            url = hit["href"]
            title = hit["title"]
            page_text = fetch_page_content(url, use_cache=True)
            # Take first 4000 characters of each page to fit context limits nicely
            snippet = page_text[:4000]
            compiled_docs.append(f"--- SOURCE: {title} ({url}) ---\n{snippet}\n")
            
        search_content = "\n".join(compiled_docs)
        if not search_content:
            search_content = "No public documentation pages retrieved successfully."
            
        # Assemble LLM prompt
        user_prompt = RESEARCH_USER_TEMPLATE.format(
            app_name=app_name,
            category=category,
            hint=hint,
            search_content=search_content
        )
        
        # Call LLM
        raw_response = self.llm_client.call(user_prompt, system_prompt=RESEARCH_SYSTEM_PROMPT)
        
        # Parse and Validate LLM response
        parsed_record = None
        if raw_response:
            parsed_record = self._extract_json(raw_response)
            
        if parsed_record:
            try:
                # Add/overwrite base properties for safety
                parsed_record["id"] = app_id
                parsed_record["app"] = app_name
                parsed_record["category"] = category
                
                # Re-calculate confidence and scores based on rule definitions for strictness
                parsed_record["confidence"] = calculate_confidence_score(parsed_record.get("evidence", []))
                readiness_score = calculate_readiness_score(parsed_record)
                parsed_record["buildability"] = get_buildability_verdict(readiness_score, parsed_record.get("self_serve_status", ""))
                
                # Check human review triggers
                parsed_record["human_review_required"] = self._evaluate_human_review_flags(parsed_record)
                
                # Validate with Pydantic schema
                validated = ResearchResultSchema(**parsed_record)
                logger.info(f"Successfully researched and validated {app_name} via LLM")
                return validated.model_dump()
                
            except Exception as e:
                logger.error(f"Pydantic validation failed for {app_name} LLM output: {e}. Falling back to default data.")
        
        # Safe fallback if LLM fails, parses poorly, or doesn't pass Pydantic schema
        logger.warning(f"LLM pass failed or returned invalid data for {app_name}. Using fallback lookup.")
        fallback_record = FALLBACK_RECORDS.get(app_id)
        if fallback_record:
            return ResearchResultSchema(**fallback_record).model_dump()
        return self._create_empty_record(app_id, app_name, category, hint)

    def _extract_json(self, text: str) -> Dict[str, Any]:
        """Tries to find and parse a JSON block from the text."""
        # Strip markdown syntax
        clean_text = re.sub(r"```json\s*", "", text)
        clean_text = re.sub(r"```\s*$", "", clean_text).strip()
        
        # Look for braces
        match = re.search(r"\{.*\}", clean_text, re.DOTALL)
        if match:
            clean_text = match.group(0)
            
        try:
            return json.loads(clean_text)
        except Exception as e:
            logger.error(f"Failed to parse JSON from text: {e}")
            return None

    def _evaluate_human_review_flags(self, record: Dict[str, Any]) -> bool:
        """Determines if the application needs human review based on heuristics."""
        if record.get("confidence", 1.0) < 0.75:
            return True
        if record.get("self_serve_status") in ["Partner/Contact Sales", "Admin Approval"]:
            return True
        if record.get("api_type") in ["Unknown", "Other"] or record.get("mcp_status") == "Unknown":
            return True
        
        # Check if evidence supports claims properly
        evidence = record.get("evidence", [])
        if not evidence:
            return True
            
        # If any claim is unverified or has low confidence
        if any(not ev.get("supports_claim") or ev.get("confidence", 0.0) < 0.6 for ev in evidence):
            return True
            
        return False

    def _create_empty_record(self, app_id: int, app_name: str, category: str, hint: str) -> Dict[str, Any]:
        """Generates a default validated record if both LLM and fallback fails."""
        record = {
            "id": app_id,
            "app": app_name,
            "category": category,
            "what_it_does": f"Application associated with {hint}.",
            "auth_methods": ["Unknown"],
            "self_serve_status": "Unknown",
            "access_requirement": "Unknown",
            "api_type": "Unknown",
            "api_breadth": "None",
            "api_documented": False,
            "mcp_status": "Unknown",
            "mcp_evidence": None,
            "buildability": "Unknown",
            "main_blocker": "No documentation retrieved.",
            "evidence": [],
            "confidence": 0.10,
            "research_notes": "Created minimal empty record due to extraction failure.",
            "human_review_required": True
        }
        return ResearchResultSchema(**record).model_dump()
