import os
import pytest
from scripts.run_research import run_research_pipeline
from scripts.run_verification import run_verification_pipeline
from agent.analyzer import run_pattern_analysis
from utils.storage import save_analysis_json
from scripts.generate_case_study import generate_case_study_html

def test_integration_pipeline():
    # Run pipeline for a small 2-app range in fallback mode
    start = 1
    end = 2
    
    # 1. Run Research
    records = run_research_pipeline(start_id=start, end_id=end, force=True, fallback=True)
    assert len(records) == 2
    assert records[0]["app"] == "Salesforce"
    assert records[1]["app"] == "HubSpot"
    
    # 2. Run Verification
    final_records, verification_logs = run_verification_pipeline()
    assert len(final_records) >= 2
    assert len(verification_logs) >= 10  # 5 checks per app minimum
    
    # 3. Pattern Analysis
    analysis = run_pattern_analysis(final_records, verification_logs)
    assert "summary" in analysis
    assert "distributions" in analysis
    save_analysis_json(analysis)
    
    # 4. Generate Case Study HTML
    generate_case_study_html()
    
    # Assert output files exist
    assert os.path.exists(os.path.join("data", "research_raw.json"))
    assert os.path.exists(os.path.join("data", "research_final.csv"))
    assert os.path.exists(os.path.join("data", "verification.csv"))
    assert os.path.exists(os.path.join("data", "analysis.json"))
    assert os.path.exists(os.path.join("output", "index.html"))
