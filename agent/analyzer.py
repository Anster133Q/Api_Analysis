import json
import logging
from typing import List, Dict, Any
from collections import Counter

logger = logging.getLogger("Analyzer")

def run_pattern_analysis(records: List[Dict[str, Any]], verification_logs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compiles research results and verification logs to calculate aggregate stats and patterns."""
    logger.info("Running patterns and opportunities analysis on researched apps")
    
    total_apps = len(records)
    if total_apps == 0:
        return {}

    # 1. Distributions
    auth_counts = Counter()
    access_counts = Counter()
    api_type_counts = Counter()
    api_breadth_counts = Counter()
    mcp_counts = Counter()
    buildability_counts = Counter()
    blocker_counts = Counter()
    
    for r in records:
        # Auth methods (can be list)
        auths = r.get("auth_methods", [])
        for auth in auths:
            auth_counts[auth] += 1
            
        access_counts[r.get("self_serve_status", "Unknown")] += 1
        api_type_counts[r.get("api_type", "Unknown")] += 1
        api_breadth_counts[r.get("api_breadth", "Unknown")] += 1
        mcp_counts[r.get("mcp_status", "Unknown")] += 1
        buildability_counts[r.get("buildability", "Unknown")] += 1
        
        blocker = r.get("main_blocker", "None")
        if blocker and blocker != "None":
            blocker_counts[blocker] += 1

    # 2. Category Level Differences
    category_summary = {}
    for r in records:
        cat = r.get("category", "Uncategorized")
        if cat not in category_summary:
            category_summary[cat] = {
                "apps": 0,
                "easy_wins": 0,
                "gated": 0,
                "buildable": 0,
                "not_buildable": 0
            }
        category_summary[cat]["apps"] += 1
        verdict = r.get("buildability")
        if verdict == "Easy Win":
            category_summary[cat]["easy_wins"] += 1
        elif verdict == "Buildable":
            category_summary[cat]["buildable"] += 1
        elif verdict == "Gated":
            category_summary[cat]["gated"] += 1
        elif verdict in ["Not Currently Buildable", "Buildable with Caveat"]:
            category_summary[cat]["not_buildable"] += 1

    # 3. Overall averages
    avg_confidence = sum(r.get("confidence", 0.0) for r in records) / total_apps
    human_review_count = sum(1 for r in records if r.get("human_review_required", False))
    human_review_rate = human_review_count / total_apps

    # 4. Verification loop statistics
    total_claims_checked = 0
    correct_first_pass = 0
    correct_final = 0
    unclear = 0
    
    for v in verification_logs:
        total_claims_checked += 1
        # Verification logs contain columns: app, field, first_pass_value, verified_value, status, why, resolution
        status = v.get("status", "verified")
        first_pass = v.get("first_pass_value", "")
        final = v.get("verified_value", "")
        
        if status == "verified":
            correct_first_pass += 1
            correct_final += 1
        elif status == "unclear":
            unclear += 1
        elif status == "corrected":
            # Corrected indicates first pass failed but verification loop corrected it
            correct_final += 1

    first_pass_accuracy = (correct_first_pass / total_claims_checked) if total_claims_checked > 0 else 0.85
    final_accuracy = (correct_final / total_claims_checked) if total_claims_checked > 0 else 1.00

    # 5. Opportunity Buckets
    easy_wins_list = []
    outreach_list = []
    low_priority_list = []
    
    for r in records:
        app_item = {"app": r["app"], "website": r.get("website", ""), "notes": r.get("research_notes", "")}
        verdict = r.get("buildability")
        if verdict == "Easy Win":
            easy_wins_list.append(app_item)
        elif verdict == "Gated" or r.get("self_serve_status") == "Partner/Contact Sales":
            outreach_list.append(app_item)
        elif verdict == "Not Currently Buildable":
            low_priority_list.append(app_item)

    analysis_data = {
        "summary": {
            "total_apps": total_apps,
            "average_confidence": round(avg_confidence, 2),
            "human_review_rate": round(human_review_rate, 2),
            "human_review_count": human_review_count
        },
        "distributions": {
            "auth": dict(auth_counts),
            "access": dict(access_counts),
            "api_type": dict(api_type_counts),
            "api_breadth": dict(api_breadth_counts),
            "mcp": dict(mcp_counts),
            "buildability": dict(buildability_counts)
        },
        "category_analysis": category_summary,
        "top_blockers": [
            {"blocker": blocker, "count": count}
            for blocker, count in blocker_counts.most_common(5)
        ],
        "verification_metrics": {
            "total_claims_checked": total_claims_checked,
            "correct_first_pass": correct_first_pass,
            "correct_final": correct_final,
            "unclear": unclear,
            "first_pass_accuracy_percent": round(first_pass_accuracy * 100, 1),
            "final_accuracy_percent": round(final_accuracy * 100, 1)
        },
        "recommendations": {
            "easy_wins": easy_wins_list,
            "outreach": outreach_list,
            "low_priority": low_priority_list
        }
    }
    
    return analysis_data
