from utils.scoring import calculate_confidence_score, calculate_readiness_score, get_buildability_verdict

def test_confidence_scoring():
    # Tier 1: Official docs + Auth docs
    evidence = [
        {"claim": "Auth docs", "url": "http://api.com/auth", "source_type": "official_auth_documentation", "supports_claim": True, "confidence": 0.9},
        {"claim": "API docs", "url": "http://api.com/docs", "source_type": "official_api_documentation", "supports_claim": True, "confidence": 0.9}
    ]
    assert calculate_confidence_score(evidence) == 0.95

    # Tier 4: Only search results
    evidence_weak = [
        {"claim": "Blog post", "url": "http://blog.com/post", "source_type": "search_result", "supports_claim": True, "confidence": 0.6}
    ]
    assert calculate_confidence_score(evidence_weak) == 0.50

def test_readiness_scoring():
    # Test maximum score (10)
    max_record = {
        "api_documented": True,
        "api_type": "REST",
        "self_serve_status": "Self-serve",
        "auth_methods": ["API Key"],
        "api_breadth": "Broad",
        "mcp_status": "Official MCP"
    }
    assert calculate_readiness_score(max_record) == 10
    
    # Test custom scenario score
    mid_record = {
        "api_documented": True,
        "api_type": "REST",
        "self_serve_status": "Paid Required", # +0
        "auth_methods": ["OAuth2"], # +0 (not simple auth)
        "api_breadth": "Medium", # +1
        "mcp_status": "No MCP Found" # +0
    }
    # Doc + type = +2, breadth = +1 -> score = 3
    assert calculate_readiness_score(mid_record) == 3

def test_verdict_mapping():
    assert get_buildability_verdict(10, "Self-serve") == "Easy Win"
    assert get_buildability_verdict(6, "Self-serve") == "Buildable"
    assert get_buildability_verdict(4, "Self-serve") == "Buildable with Caveat"
    # Gated due to admin approval
    assert get_buildability_verdict(10, "Admin Approval") == "Gated"
