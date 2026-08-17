import argparse
import sys
import os
import logging
from dotenv import load_dotenv

# Add workspace directory to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scripts.run_research import run_research_pipeline
from scripts.run_verification import run_verification_pipeline
from agent.analyzer import run_pattern_analysis
from utils.storage import save_analysis_json
from scripts.generate_case_study import generate_case_study_html

# Setup logger
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("MainPipeline")

def main():
    load_dotenv()
    
    parser = argparse.ArgumentParser(description="AI Product Ops Research Agent Pipeline")
    parser.add_argument("--start", type=int, default=1, help="Start app ID range (1-100)")
    parser.add_argument("--end", type=int, default=100, help="End app ID range (1-100)")
    parser.add_argument("--force", action="store_true", help="Force re-running research and overwrite checkpoints")
    parser.add_argument("--fallback", action="store_true", default=True, help="Force using the deterministic fallback database (default is True for free execution)")
    parser.add_argument("--llm", dest="fallback", action="store_false", help="Run dynamic live web research agent using LLM API key configured in .env")
    
    args = parser.parse_args()
    
    logger.info("=== STARTING COMPOSIO PRODUCT OPS RESEARCH PIPELINE ===")
    
    # 1. Run Research
    logger.info("--- Step 1: Running Research Pipeline ---")
    research_results = run_research_pipeline(
        start_id=args.start,
        end_id=args.end,
        force=args.force,
        fallback=args.fallback
    )
    logger.info(f"Research pipeline finished. Processed {len(research_results)} records.")
    
    # 2. Run Verification
    logger.info("--- Step 2: Running Verification Agent ---")
    final_records, verification_logs = run_verification_pipeline()
    logger.info(f"Verification pipeline finished. Audited {len(verification_logs)} claims across all apps.")
    
    # 3. Run Pattern Analysis
    logger.info("--- Step 3: Compiling Analytics & Opportunities ---")
    analysis_data = run_pattern_analysis(final_records, verification_logs)
    save_analysis_json(analysis_data)
    logger.info("Pattern analysis JSON generated successfully.")
    
    # 4. Generate Case Study
    logger.info("--- Step 4: Generating HTML Case Study Dashboard ---")
    generate_case_study_html()
    
    logger.info("=== PIPELINE RUN COMPLETE ===")
    logger.info("Verify your output folder: 'output/index.html' contains the interactive dashboard.")

if __name__ == "__main__":
    main()
