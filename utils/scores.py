"""Numeric scores for repo health and ATS resume compatibility."""

import re

REPO_CHECK_POINTS = {
    "has_readme": 18,
    "has_license": 12,
    "has_gitignore": 12,
    "has_dependency_file": 12,
    "has_tests": 22,
    "has_ci": 16,
    "has_env_example": 8,
}

ATS_SECTION_PATTERNS = [
    r"(?im)^(experience|work\s+history|employment)\b",
    r"(?im)^(education|academic)\b",
    r"(?im)^(skills|technical\s+skills|core\s+competencies)\b",
    r"(?im)^(summary|profile|objective)\b",
]


def compute_repo_health_score(facts: dict) -> dict:
    checks = facts.get("checks") or {}
    breakdown = {}
    earned = 0
    possible = sum(REPO_CHECK_POINTS.values())

    for key, points in REPO_CHECK_POINTS.items():
        passed = bool(checks.get(key))
        if key == "has_readme" and passed:
            lines = checks.get("readme_lines")
            # Only enforce line count when measured (local clone); API-only scans
            # may omit readme_lines — do not treat that as a missing README.
            if lines is not None and lines < 8:
                passed = False
                points = points // 2
        breakdown[key] = {"passed": passed, "points": points if passed else 0}
        if passed:
            earned += points

    penalties = []
    if checks.get("env_committed"):
        penalties.append({"reason": ".env committed (security risk)", "points": -25})
        earned = max(0, earned - 25)

    if facts.get("large_files"):
        penalties.append({"reason": "Large files in repo", "points": -5})
        earned = max(0, earned - 5)

    score = round(min(100, max(0, 100 * earned / possible))) if possible else 0

    grade = "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 55 else "D" if score >= 40 else "F"

    return {
        "score": score,
        "grade": grade,
        "earned_points": earned,
        "max_points": possible,
        "breakdown": breakdown,
        "penalties": penalties,
    }


def compute_ats_score(resume: str, job_description: str, keyword_overlap: dict | None = None) -> dict:
    resume = (resume or "").strip()
    job_description = (job_description or "").strip()

    if keyword_overlap is None:
        def _tokens(s: str) -> set[str]:
            return {
                w.lower()
                for w in re.findall(r"[a-zA-Z][a-zA-Z0-9+#.]{1,}", s)
                if len(w) > 2
            }

        r_t, j_t = _tokens(resume), _tokens(job_description)
        overlap = r_t & j_t if j_t else set()
        keyword_overlap = {
            "match_percent": round(100 * len(overlap) / len(j_t)) if j_t else 0,
            "matching_keywords": sorted(overlap)[:25],
            "missing_keywords": sorted(j_t - r_t)[:25] if j_t else [],
        }

    kw_pct = keyword_overlap.get("match_percent", 0)
    keyword_pts = round(0.4 * kw_pct)

    sections_found = sum(1 for pat in ATS_SECTION_PATTERNS if re.search(pat, resume))
    section_pts = min(20, sections_found * 5)

    words = len(resume.split())
    if 250 <= words <= 900:
        length_pts = 10
    elif 150 <= words < 250 or 900 < words <= 1200:
        length_pts = 6
    else:
        length_pts = 2

    metrics_pts = 10 if re.search(r"\d+%|\$\d|%\s|increased|reduced|\d+\+", resume, re.I) else 3

    contact_pts = 0
    if re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", resume):
        contact_pts += 5
    if re.search(r"(\+?\d[\d\s\-().]{8,}\d|linkedin\.com/in/)", resume, re.I):
        contact_pts += 5

    long_lines = sum(1 for line in resume.splitlines() if len(line) > 120)
    format_pts = 10 if long_lines < 3 and resume.count("\t") < 5 else 5

    missing = keyword_overlap.get("missing_keywords") or []
    critical_missing = len(missing[:10])
    keyword_gap_penalty = min(15, critical_missing)

    total = max(
        0,
        min(100, keyword_pts + section_pts + length_pts + metrics_pts + contact_pts + format_pts - keyword_gap_penalty // 2),
    )

    breakdown = {
        "keywords": {"score": keyword_pts, "max": 40, "detail": f"{kw_pct}% JD keyword overlap"},
        "sections": {"score": section_pts, "max": 20, "detail": f"{sections_found}/4 standard sections"},
        "length": {"score": length_pts, "max": 10, "detail": f"{words} words"},
        "metrics": {"score": metrics_pts, "max": 10, "detail": "Quantified achievements"},
        "contact": {"score": contact_pts, "max": 10, "detail": "Email / phone / LinkedIn"},
        "formatting": {"score": format_pts, "max": 10, "detail": "ATS-friendly formatting"},
    }

    grade = "Excellent" if total >= 85 else "Good" if total >= 70 else "Fair" if total >= 55 else "Needs work"

    tips = []
    if section_pts < 15:
        tips.append("Add clear section headers: Summary, Experience, Skills, Education.")
    if keyword_pts < 25:
        tips.append("Mirror important keywords from the job description (where truthful).")
    if metrics_pts < 8:
        tips.append("Add metrics (%, $, team size, latency improvements).")
    if contact_pts < 8:
        tips.append("Include email and LinkedIn URL at the top.")
    if missing:
        tips.append(f"Missing JD terms: {', '.join(missing[:8])}")

    return {
        "ats_score": total,
        "grade": grade,
        "breakdown": breakdown,
        "missing_keywords": missing[:15],
        "tips": tips,
    }
