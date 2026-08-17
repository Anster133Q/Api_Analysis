from typing import List, Dict, Any

def calculate_confidence_score(evidence_list: List[Dict[str, Any]]) -> float:
    """Calculates overall research confidence based on the types of sources verified.
    
    Rules:
    - Official API docs + Auth docs verified: 0.90 - 1.00
    - Official docs but incomplete access info: 0.75 - 0.89
    - Official + third-party references: 0.60 - 0.74
    - Only weak external evidence (search/blogs): 0.40 - 0.59
    - No reliable evidence: < 0.40
    """
    if not evidence_list:
        return 0.10

    source_types = set()
    for e in evidence_list:
        if e.get("supports_claim") and e.get("confidence", 0) > 0.5:
            source_types.add(e.get("source_type"))

    # Determine highest confidence tier
    has_api_docs = "official_api_documentation" in source_types
    has_dev_docs = "official_developer_documentation" in source_types
    has_auth_docs = "official_auth_documentation" in source_types or any("auth" in str(e.get("url", "")).lower() for e in evidence_list)
    has_github = "official_github" in source_types
    
    if (has_api_docs or has_dev_docs) and has_auth_docs:
        return 0.95
    elif has_api_docs or has_dev_docs:
        return 0.85
    elif (has_api_docs or has_dev_docs or has_github) and "search_result" in source_types:
        return 0.70
    elif "search_result" in source_types or "community" in source_types:
        return 0.50
    else:
        return 0.30

def calculate_readiness_score(record: Dict[str, Any]) -> int:
    """Computes the buildability score (0 to 10 points) based on:
    - Public API availability (+2)
    - Self-serve developer access (+2)
    - Simple authentication (API Key, Bearer Token, Personal Access Token) (+2)
    - Broad API scope/breadth (+2)
    - MCP server exists (Official or Third-party) (+2)
    """
    score = 0
    
    # 1. Public API Availability
    if record.get("api_documented") is True and record.get("api_type") not in ["None Found", "Unknown"]:
        score += 2
        
    # 2. Self-serve Developer Access
    self_serve = record.get("self_serve_status", "")
    if self_serve in ["Self-serve", "Trial/Self-serve"]:
        score += 2
        
    # 3. Simple Authentication
    auths = record.get("auth_methods", [])
    simple_auths = ["API Key", "Bearer Token", "Personal Access Token"]
    if any(auth in simple_auths for auth in auths):
        score += 2
        
    # 4. Broad API Breadth
    breadth = record.get("api_breadth", "")
    if breadth == "Broad":
        score += 2
    elif breadth == "Medium":
        score += 1
        
    # 5. MCP Server Availability
    mcp = record.get("mcp_status", "")
    if mcp in ["Official MCP", "Third-party MCP"]:
        score += 2
    elif mcp == "MCP Mentioned":
        score += 1
        
    return score

def get_buildability_verdict(score: int, self_serve_status: str) -> str:
    """Classifies the application based on its readiness score:
    - 8–10: Easy Win
    - 6–7: Buildable
    - 4–5: Buildable with Caveat
    - 2–3: Gated
    - 0–1: Not Currently Buildable
    """
    # Force gated status if access requires partner/contact sales or admin approval
    if self_serve_status in ["Partner/Contact Sales", "Admin Approval"]:
        return "Gated"
        
    if score >= 8:
        return "Easy Win"
    elif score >= 6:
        return "Buildable"
    elif score >= 4:
        return "Buildable with Caveat"
    elif score >= 2:
        return "Gated"
    else:
        return "Not Currently Buildable"
