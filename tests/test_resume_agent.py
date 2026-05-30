from agents.router_agent import RouterAgent
from agents.resume_job_agent import ResumeJobAgent


def test_router_resume():
    router = RouterAgent()
    assert router.route("Compare my resume to this job description") == "resume"
    assert router.route("ATS match score for my CV") == "resume"


def test_resume_parse_labeled_sections():
    agent = ResumeJobAgent()
    text = """RESUME:
Jane Doe
Python developer

JOB DESCRIPTION:
Hiring Python engineer with FastAPI"""
    resume, job = agent.parse_inputs(text)
    assert resume and "Jane Doe" in resume
    assert job and "FastAPI" in job


def test_resume_keyword_overlap():
    agent = ResumeJobAgent()
    overlap = agent._keyword_overlap(
        "Python FastAPI SQL 5 years backend",
        "Python FastAPI REST API PostgreSQL required",
    )
    assert overlap["match_percent"] > 0
    assert "python" in overlap["matching_keywords"]
