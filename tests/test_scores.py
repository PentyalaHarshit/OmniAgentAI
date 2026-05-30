from utils.scores import compute_repo_health_score, compute_ats_score


def test_remote_readme_not_penalized_without_line_count():
    facts = {
        "checks": {
            "has_readme": True,
            "has_license": False,
            "has_gitignore": False,
            "has_dependency_file": False,
            "has_tests": False,
            "has_ci": False,
            "has_env_example": False,
        }
    }
    h = compute_repo_health_score(facts)
    assert h["breakdown"]["has_readme"]["passed"] is True
    assert h["breakdown"]["has_readme"]["points"] == 18


def test_repo_health_score():
    facts = {
        "checks": {
            "has_readme": True,
            "readme_lines": 20,
            "has_license": True,
            "has_gitignore": True,
            "has_dependency_file": True,
            "has_tests": False,
            "has_ci": False,
            "has_env_example": False,
            "env_committed": False,
        }
    }
    h = compute_repo_health_score(facts)
    assert 0 <= h["score"] <= 100
    assert h["grade"] in "ABCDF"


def test_ats_score():
    resume = """Jane Doe
jane@email.com | linkedin.com/in/jane

Summary
Experienced Python developer.

Experience
Acme Corp — increased throughput 40%

Skills
Python, FastAPI, SQL

Education
BS Computer Science
"""
    job = "Python FastAPI REST API PostgreSQL required 5 years experience"
    ats = compute_ats_score(resume, job)
    assert ats["ats_score"] >= 50
    assert "breakdown" in ats
