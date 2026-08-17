import pytest
from pydantic import ValidationError
from agent.schemas import ResearchResultSchema, EvidenceSchema

def test_evidence_schema_valid():
    data = {
        "claim": "Uses OAuth2",
        "url": "https://api.slack.com",
        "source_type": "official_api_documentation",
        "source_title": "Slack API Guide",
        "supports_claim": True,
        "confidence": 0.95
    }
    evidence = EvidenceSchema(**data)
    assert evidence.claim == "Uses OAuth2"
    assert evidence.supports_claim is True

def test_research_result_schema_valid():
    data = {
        "id": 1,
        "app": "Salesforce",
        "category": "CRM and Sales",
        "what_it_does": "CRM systems",
        "auth_methods": ["OAuth2"],
        "self_serve_status": "Trial/Self-serve",
        "access_requirement": "Paid with Free Trial",
        "api_type": "REST + GraphQL",
        "api_breadth": "Broad",
        "api_documented": True,
        "mcp_status": "Third-party MCP",
        "mcp_evidence": "https://github.com/mcp-server",
        "buildability": "Buildable",
        "main_blocker": "None",
        "evidence": [],
        "confidence": 0.95,
        "research_notes": "All good.",
        "human_review_required": False
    }
    result = ResearchResultSchema(**data)
    assert result.app == "Salesforce"
    assert "OAuth2" in result.auth_methods

def test_research_result_invalid_auth():
    data = {
        "id": 1,
        "app": "Salesforce",
        "category": "CRM and Sales",
        "what_it_does": "CRM systems",
        "auth_methods": ["InvalidAuthType"],  # Invalid
        "self_serve_status": "Trial/Self-serve",
        "access_requirement": "Paid with Free Trial",
        "api_type": "REST + GraphQL",
        "api_breadth": "Broad",
        "api_documented": True,
        "mcp_status": "Third-party MCP",
        "mcp_evidence": "https://github.com/mcp-server",
        "buildability": "Buildable",
        "main_blocker": "None",
        "evidence": [],
        "confidence": 0.95,
        "research_notes": "All good.",
        "human_review_required": False
    }
    with pytest.raises(ValidationError):
        ResearchResultSchema(**data)
        
def test_research_result_invalid_buildability():
    data = {
        "id": 1,
        "app": "Salesforce",
        "category": "CRM and Sales",
        "what_it_does": "CRM systems",
        "auth_methods": ["OAuth2"],
        "self_serve_status": "Trial/Self-serve",
        "access_requirement": "Paid with Free Trial",
        "api_type": "REST + GraphQL",
        "api_breadth": "Broad",
        "api_documented": True,
        "mcp_status": "Third-party MCP",
        "mcp_evidence": "https://github.com/mcp-server",
        "buildability": "Super Easy Win",  # Invalid
        "main_blocker": "None",
        "evidence": [],
        "confidence": 0.95,
        "research_notes": "All good.",
        "human_review_required": False
    }
    with pytest.raises(ValidationError):
        ResearchResultSchema(**data)
