"""
scoring.py
----------
Transparent, explainable candidate scoring and ranking logic.

Final Match Score (0-100) is a weighted combination of:
    - Text/Semantic Similarity (TF-IDF + Cosine Similarity)  -> 40%
    - Skill Match Percentage (dictionary-based skill overlap) -> 60%

Skills are weighted higher because, for recruiter-facing screening,
concrete required-skill coverage is generally a stronger, more
explainable signal than general document similarity. Both weights
are defined as constants below so they can be tuned transparently.

No score is ever randomly generated - every number here is derived
directly from the text/skill computations.
"""

TEXT_SIMILARITY_WEIGHT = 0.40
SKILL_MATCH_WEIGHT = 0.60


def calculate_final_score(text_similarity, skill_match_percentage):
    """
    Combines text similarity and skill match percentage into one
    final score between 0 and 100.

    Args:
        text_similarity (float): 0-100
        skill_match_percentage (float): 0-100

    Returns:
        float: final score rounded to 2 decimals
    """
    score = (text_similarity * TEXT_SIMILARITY_WEIGHT) + (
        skill_match_percentage * SKILL_MATCH_WEIGHT
    )
    return round(min(100.0, max(0.0, score)), 2)


def get_recommendation(final_score):
    """
    Maps a final score to a human-readable recommendation label.
    """
    if final_score >= 85:
        return "Strong Match"
    elif final_score >= 70:
        return "Good Match"
    elif final_score >= 50:
        return "Moderate Match"
    else:
        return "Low Match"


def build_candidate_result(candidate_name, filename, text_similarity,
                            skill_comparison, resume_skills):
    """
    Assembles the full result object for a single candidate.
    """
    final_score = calculate_final_score(
        text_similarity, skill_comparison["skill_match_percentage"]
    )

    return {
        "candidate_name": candidate_name,
        "filename": filename,
        "final_score": final_score,
        "recommendation": get_recommendation(final_score),
        "text_similarity_score": text_similarity,
        "skill_match_score": skill_comparison["skill_match_percentage"],
        "matched_skills": skill_comparison["matched_skills"],
        "missing_skills": skill_comparison["missing_skills"],
        "extracted_skills": resume_skills,
        "score_breakdown": {
            "text_similarity_weight": TEXT_SIMILARITY_WEIGHT,
            "skill_match_weight": SKILL_MATCH_WEIGHT,
            "text_similarity_contribution": round(
                text_similarity * TEXT_SIMILARITY_WEIGHT, 2
            ),
            "skill_match_contribution": round(
                skill_comparison["skill_match_percentage"] * SKILL_MATCH_WEIGHT, 2
            ),
        },
    }


def rank_candidates(candidate_results):
    """
    Sorts candidates by final_score descending and assigns rank numbers.
    """
    ranked = sorted(candidate_results, key=lambda c: c["final_score"], reverse=True)
    for i, candidate in enumerate(ranked, start=1):
        candidate["rank"] = i
    return ranked


def build_summary(ranked_candidates):
    """
    Builds the dashboard summary stats: total candidates, average score,
    top candidate, and number of strong matches.
    """
    if not ranked_candidates:
        return {
            "total_candidates": 0,
            "average_score": 0.0,
            "top_candidate": None,
            "strong_matches": 0,
        }

    total = len(ranked_candidates)
    avg_score = round(
        sum(c["final_score"] for c in ranked_candidates) / total, 2
    )
    top_candidate = ranked_candidates[0]["candidate_name"]
    strong_matches = sum(
        1 for c in ranked_candidates if c["recommendation"] == "Strong Match"
    )

    return {
        "total_candidates": total,
        "average_score": avg_score,
        "top_candidate": top_candidate,
        "strong_matches": strong_matches,
    }
