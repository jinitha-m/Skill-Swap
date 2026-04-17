import json
import math
import os
from typing import List, Dict, Any, Optional


def _load_tutors() -> List[Dict[str, Any]]:
    """Load the tutors dataset from the AI_model directory (safe for imports)."""
    base_dir = os.path.dirname(__file__)
    data_path = os.path.join(base_dir, "AI_model", "users_dataset.json")
    # Fallback if file is next to this script (legacy)
    if not os.path.exists(data_path):
        data_path = os.path.join(base_dir, "users_dataset.json")
    with open(data_path, "r", encoding="utf-8") as f:
        return json.load(f)


def recommend_tutors(skill: str, learner_email: str, top_n: int = 3) -> List[Dict[str, Any]]:
    """Return top tutor recommendations for a requested skill.

    This function is safe to import in Django (no CLI prompts, no termcolor dependency).

    Args:
        skill: requested skill name (case-insensitive)
        learner_email: learner's email to infer department/mode when available
        top_n: number of top results to return

    Returns:
        List of tutor dicts (name, email, department, preferred_mode, final_score, badge, skill_score, reason, confidence)
    """
    tutors = _load_tutors()

    # Try to infer learner preferences from their email in dataset
    learner = next((t for t in tutors if t.get("email") == learner_email), None)
    learner_dept = learner.get("department") if learner else "Any"
    learner_mode = learner.get("preferred_mode") if learner else "Any"

    # Allow filters but keep simple: no additional preferred_mode/department from external call
    filtered_tutors = tutors

    recommended_tutors: List[Dict[str, Any]] = []

    for tutor in filtered_tutors:
        skills = [s.lower() for s in tutor.get("skills_can_teach", [])]

        skill_match = 1.0 if skill.lower() in skills else 0.6 if any(skill.lower() in s for s in skills) else 0.0

        dept_bonus = 0.1 if (learner_dept != "Any" and tutor.get("department") == learner_dept) else 0
        mode_bonus = 0.05 if (learner_mode != "Any" and tutor.get("preferred_mode") == learner_mode) else 0
        rating_weight = tutor.get("rating", 4.0) / 5
        activity_weight = tutor.get("activity_score", 0.5)
        experience = tutor.get("experience", 1)

        base_score = (skill_match * 0.5) + (rating_weight * 0.25) + (activity_weight * 0.15) + (dept_bonus + mode_bonus)
        final_score = round(min(base_score + math.log1p(max(experience, 0)) * 0.05, 1), 3)

        # Skill test info (optional)
        # skill keys in dataset can be title case; try both
        test_info = tutor.get("skill_tests", {}).get(skill, {}) or next(
            (v for k, v in tutor.get("skill_tests", {}).items() if k.lower() == skill.lower()), {}
        )
        badge = test_info.get("badge", "N/A")
        score = test_info.get("score", "N/A")

        # Explanation generation
        reason = []
        if tutor.get("department") == learner_dept and learner_dept != "Any":
            reason.append("Same department")
        if tutor.get("rating", 0) >= 4.5:
            reason.append("High rating")
        if tutor.get("activity_score", 0) >= 0.8:
            reason.append("Highly active")
        if badge != "N/A":
            reason.append("Completed skill test")
        explanation = ", ".join(reason) if reason else "Strong skill match"

        # Confidence label
        confidence = "High" if final_score > 0.9 else "Medium" if final_score > 0.75 else "Low"

        recommended_tutors.append({
            "name": tutor.get("name"),
            "email": tutor.get("email"),
            "department": tutor.get("department"),
            "preferred_mode": tutor.get("preferred_mode"),
            "final_score": final_score,
            "badge": badge,
            "skill_score": score,
            "reason": explanation,
            "confidence": confidence,
        })

    recommended_tutors.sort(key=lambda x: x["final_score"], reverse=True)
    return recommended_tutors[:top_n]


def _cli():
    # Lightweight CLI kept under a function so importing doesn't trigger I/O
    try:
        # termcolor is optional for pretty output; fall back gracefully
        from termcolor import colored
    except Exception:
        def colored(s, *a, **k):
            return s

    base_dir = os.path.dirname(__file__)
    # Default to users file next to this script for CLI (legacy)
    data_path = os.path.join(base_dir, "users_dataset.json")
    if not os.path.exists(data_path):
        # try AI_model folder
        data_path = os.path.join(base_dir, "AI_model", "users_dataset.json")

    tutors = []
    if os.path.exists(data_path):
        with open(data_path, "r", encoding="utf-8") as f:
            tutors = json.load(f)

    print(colored("🎓 Welcome to SkillSwap AI Tutor Matcher", "cyan", attrs=["bold"]))
    learner_name = input("Enter your name: ").strip()
    learner_email = input("Enter your email: ").strip()
    learner_dept = input("Enter your department (e.g., AIML, CSE, ECE, CIVIL, EEE): ").strip().upper()
    learner_mode = input("Preferred learning mode (Online / Offline / Hybrid / Any): ").strip().capitalize()
    skill = input("Enter the skill you want to learn (e.g., Python, C++, ML, Leadership): ").strip().title()

    preferred_mode = input("Do you want tutors with a specific mode? (Online/Offline/Hybrid/Any): ").strip().capitalize()
    preferred_dept = input("Do you want tutors from a specific department? (Dept name / Any): ").strip().upper()

    # Use recommend_tutors logic but simple filtering
    results = recommend_tutors(skill, learner_email, top_n=3)

    print("\n" + colored(f"📚 Skill Recommendation Results for: {skill}", "magenta", attrs=["bold"]))
    if not results:
        print(colored("No suitable tutors found.", "red"))
    else:
        for i, tutor in enumerate(results, 1):
            print(colored(f"\n#{i}. 👩‍🏫 {tutor['name']} ({tutor['email']})", "cyan", attrs=["bold"]))
            print(colored(f"   🏫 Dept: {tutor['department']} | Mode: {tutor['preferred_mode']}", "yellow"))
            print(colored(f"   📈 Score: {tutor['final_score']} | Badge: {tutor['badge']} ({tutor['skill_score']})", "green"))
            print(colored(f"   🔍 Reason: {tutor['reason']}", "white"))
            print(colored(f"   🤖 Confidence: {tutor['confidence']}", "blue"))

    output = {
        "learner_name": learner_name,
        "learner_email": learner_email,
        "requested_skill": skill,
        "recommendations": results,
    }

    out_file = f"recommendations_{skill.lower()}.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4)

    print(colored("\n✅ Top tutor recommendations saved successfully!", "green", attrs=["bold"]))


if __name__ == "__main__":
    _cli()
