import os
import sys
import json
import logging
import pandas as pd

# Add workspace to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.storage import load_raw_research

logger = logging.getLogger("GenerateCaseStudy")
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

def generate_case_study_html():
    """Combines case_study.html template with analysis data to write output/index.html."""
    logger.info("Generating index.html dashboard case study")
    
    template_path = os.path.join("templates", "case_study.html")
    output_dir = "output"
    output_path = os.path.join(output_dir, "index.html")
    
    if not os.path.exists(template_path):
        logger.error(f"Template not found at {template_path}!")
        return
        
    os.makedirs(output_dir, exist_ok=True)
    
    # Load analysis data
    analysis_path = os.path.join("data", "analysis.json")
    if os.path.exists(analysis_path):
        with open(analysis_path, "r", encoding="utf-8") as f:
            analysis_data = json.load(f)
    else:
        logger.warning("analysis.json not found, using empty structure.")
        analysis_data = {}
        
    # Load final research records
    research_csv_path = os.path.join("data", "research_final.csv")
    if os.path.exists(research_csv_path):
        df_records = pd.read_csv(research_csv_path)
        records = df_records.to_dict(orient="records")
    else:
        # Fall back to raw records
        raw = load_raw_research()
        records = list(raw.values())
        
    # Load verification logs
    verification_csv_path = os.path.join("data", "verification.csv")
    if os.path.exists(verification_csv_path):
        df_ver = pd.read_csv(verification_csv_path)
        verification_logs = df_ver.to_dict(orient="records")
    else:
        verification_logs = []
        
    # Read HTML template
    with open(template_path, "r", encoding="utf-8") as f:
        html_content = f.read()
        
    # Build injection script
    injection = f"""
    <script>
        window.ANALYSIS_DATA = {json.dumps(analysis_data, ensure_ascii=False)};
        window.FINAL_RECORDS = {json.dumps(records, ensure_ascii=False)};
        window.VERIFICATION_LOGS = {json.dumps(verification_logs, ensure_ascii=False)};
    </script>
    """
    
    # Replace placeholder in template
    if "<!-- DATA_INJECTION_PLACEHOLDER -->" in html_content:
        html_content = html_content.replace("<!-- DATA_INJECTION_PLACEHOLDER -->", injection)
    else:
        # Prepend to head if placeholder is missing
        html_content = html_content.replace("<head>", f"<head>{injection}")
        
    # Write to output file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    logger.info(f"Successfully generated case study dashboard at {output_path}")

if __name__ == "__main__":
    generate_case_study_html()
