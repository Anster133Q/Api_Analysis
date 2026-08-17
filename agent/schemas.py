from typing import List, Optional
from pydantic import BaseModel, Field, field_validator

# Controlled Vocabularies
AUTH_METHODS = ["OAuth2", "API Key", "Bearer Token", "Personal Access Token", "Basic Auth", "JWT", "Session/Cookie", "Other", "Unknown"]
SELF_SERVE_STATUS = ["Self-serve", "Trial/Self-serve", "Paid Required", "Admin Approval", "Partner/Contact Sales", "Unknown"]
API_TYPES = ["REST", "GraphQL", "REST + GraphQL", "SDK", "CLI", "Other", "None Found", "Unknown"]
MCP_STATUSES = ["Official MCP", "Third-party MCP", "MCP Mentioned", "No MCP Found", "Unknown"]
BUILDABILITY_VERDICTS = ["Easy Win", "Buildable", "Buildable with Caveat", "Gated", "Not Currently Buildable", "Unknown"]

class EvidenceSchema(BaseModel):
    claim: str = Field(description="The conclusion or fact this evidence supports.")
    url: str = Field(description="The source URL.")
    source_type: str = Field(description="Type of source, e.g., official_developer_documentation, official_github, search_result, etc.")
    source_title: str = Field(description="Title of the page or document.")
    supports_claim: bool = Field(description="Whether the document actually supports the claim.")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score for this specific piece of evidence.")

class ResearchResultSchema(BaseModel):
    id: int = Field(description="App unique ID matching apps.csv.")
    app: str = Field(description="Name of the application.")
    category: str = Field(description="App category.")
    what_it_does: str = Field(description="A brief description of what the app does.")
    
    auth_methods: List[str] = Field(description="Authentication methods supported (e.g. OAuth2, API Key).")
    self_serve_status: str = Field(description="Self-serve status (Self-serve, Partner/Contact Sales, etc.).")
    access_requirement: str = Field(description="Access requirement details (e.g. Paid, Free Trial, Free).")
    
    api_type: str = Field(description="API type (REST, GraphQL, SDK, etc.).")
    api_breadth: str = Field(description="Estimated scope of the API (Broad, Medium, Narrow, None).")
    api_documented: bool = Field(description="Whether public API documentation exists.")
    
    mcp_status: str = Field(description="MCP support status.")
    mcp_evidence: Optional[str] = Field(None, description="Evidence URL or repository link for MCP support.")
    
    buildability: str = Field(description="Final buildability verdict.")
    main_blocker: str = Field(description="Main blocker preventing integration (or 'None' if buildable).")
    
    evidence: List[EvidenceSchema] = Field(description="Supporting evidence references.")
    confidence: float = Field(ge=0.0, le=1.0, description="Overall confidence score for the research.")
    research_notes: str = Field(description="Internal notes or context about findings.")
    human_review_required: bool = Field(description="Whether human review is flagged.")

    @field_validator('auth_methods')
    def validate_auth_methods(cls, v):
        for method in v:
            if method not in AUTH_METHODS:
                raise ValueError(f"Invalid auth method: {method}. Must be one of {AUTH_METHODS}")
        return v

    @field_validator('self_serve_status')
    def validate_self_serve(cls, v):
        if v not in SELF_SERVE_STATUS:
            raise ValueError(f"Invalid self-serve status: {v}. Must be one of {SELF_SERVE_STATUS}")
        return v

    @field_validator('api_type')
    def validate_api_type(cls, v):
        if v not in API_TYPES:
            raise ValueError(f"Invalid API type: {v}. Must be one of {API_TYPES}")
        return v

    @field_validator('mcp_status')
    def validate_mcp_status(cls, v):
        if v not in MCP_STATUSES:
            raise ValueError(f"Invalid MCP status: {v}. Must be one of {MCP_STATUSES}")
        return v

    @field_validator('buildability')
    def validate_buildability(cls, v):
        if v not in BUILDABILITY_VERDICTS:
            raise ValueError(f"Invalid buildability verdict: {v}. Must be one of {BUILDABILITY_VERDICTS}")
        return v
