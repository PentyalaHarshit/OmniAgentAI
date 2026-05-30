import re
from llm import ask_llm, is_llm_unavailable
from utils.scores import compute_ats_score


class ResumeJobAgent:
    """Compare a resume/CV against a job description and surface fit, gaps, and tips."""

    _RESUME_MARKERS = (
        r"(?im)^(?:resume|cv)\s*:\s*",
        r"(?im)^---\s*resume\s*---\s*$",
    )
    _JOB_MARKERS = (
        r"(?im)^(?:job(?:\s*description)?|jd|position)\s*:\s*",
        r"(?im)^---\s*job\s*---\s*$",
    )

    def parse_inputs(self, text: str) -> tuple[str | None, str | None]:
        """Extract resume and job description blocks from free-form chat text."""
        if not text or not text.strip():
            return None, None

        normalized = text.replace("\r\n", "\n").strip()

        resume_match = None
        job_match = None
        for pat in self._RESUME_MARKERS:
            resume_match = re.search(pat, normalized)
            if resume_match:
                break
        for pat in self._JOB_MARKERS:
            job_match = re.search(pat, normalized)
            if job_match:
                break

        if resume_match and job_match:
            start_r, start_j = resume_match.end(), job_match.end()
            if resume_match.start() < job_match.start():
                resume = normalized[start_r:job_match.start()].strip()
                job = normalized[start_j:].strip()
            else:
                job = normalized[start_j:resume_match.start()].strip()
                resume = normalized[start_r:].strip()
            if resume and job:
                return resume, job

        if "---" in normalized:
            parts = [p.strip() for p in re.split(r"\n?---+\n?", normalized) if p.strip()]
            if len(parts) >= 2:
                return parts[0], parts[1]

        return None, None

    def _keyword_overlap(self, resume: str, job_description: str) -> dict:
        def tokens(s: str) -> set[str]:
            return {
                w.lower()
                for w in re.findall(r"[a-zA-Z][a-zA-Z0-9+#.]{1,}", s)
                if len(w) > 2
            }

        resume_t = tokens(resume)
        job_t = tokens(job_description)
        if not job_t:
            return {"match_percent": 0, "matching_keywords": [], "missing_keywords": []}

        overlap = resume_t & job_t
        missing = sorted(job_t - resume_t)[:25]
        matching = sorted(overlap)[:25]
        pct = round(100 * len(overlap) / len(job_t))

        return {
            "match_percent": pct,
            "matching_keywords": matching,
            "missing_keywords": missing,
        }

    def compare(self, resume: str, job_description: str) -> dict:
        resume = (resume or "").strip()
        job_description = (job_description or "").strip()

        if not resume or not job_description:
            return {
                "error": "Both resume and job description are required.",
                "match_percent": None,
            }

        overlap = self._keyword_overlap(resume, job_description)
        ats = compute_ats_score(resume, job_description, overlap)

        system = """You are an expert career coach and technical recruiter.
Compare the candidate resume to the job description.
Be specific, actionable, and honest. Use bullet lists where helpful."""

        prompt = f"""Analyze how well this resume fits the job description.

Return sections with these exact headings:

## Match score
A number from 0-100 and one sentence explaining it.

## Strengths
Bullet list of resume strengths relative to this role.

## Gaps
Bullet list of missing skills, experience, or keywords.

## Keywords to add
Terms from the job description that should appear on the resume (if missing).

## Tailoring suggestions
3-5 concrete edits to improve the resume for this job.

## Interview focus
Topics the candidate should prepare to discuss.

---
RESUME:
{resume[:12000]}

---
JOB DESCRIPTION:
{job_description[:12000]}
"""

        analysis = ask_llm(prompt, system=system, timeout=120)

        result = {
            "match_percent": overlap["match_percent"],
            "ats_score": ats["ats_score"],
            "ats": ats,
            "keyword_overlap": overlap,
            "analysis": analysis,
        }

        if is_llm_unavailable(analysis):
            result["analysis"] = self._fallback_analysis(resume, job_description, overlap)
            result["llm_note"] = "LLM unavailable; showing keyword-based analysis only."

        return result

    def _fallback_analysis(
        self, resume: str, job_description: str, overlap: dict
    ) -> str:
        matching = ", ".join(overlap["matching_keywords"][:15]) or "(none detected)"
        missing = ", ".join(overlap["missing_keywords"][:15]) or "(none detected)"
        return f"""## Match score
{overlap['match_percent']}/100 (keyword overlap estimate)

## Strengths
- Resume shares terminology with the job description in areas such as: {matching}

## Gaps
- Consider adding experience or keywords related to: {missing}

## Tailoring suggestions
- Mirror important terms from the job description where you have real experience.
- Quantify impact (metrics, scale, outcomes) for top requirements.
- Move the most relevant skills and projects toward the top of the resume.

## Interview focus
- Prepare examples for each major requirement in the job description.
"""

    def run(self, query: str) -> dict:
        resume, job = self.parse_inputs(query)

        if resume and job:
            return self.compare(resume, job)

        return {
            "answer": (
                "To compare your resume with a job description, paste both in one message using "
                "labeled sections or a `---` divider.\n\n"
                "Example:\n"
                "RESUME:\n"
                "Jane Doe | Python developer ...\n\n"
                "JOB DESCRIPTION:\n"
                "We are hiring a Python engineer with FastAPI experience ...\n\n"
                "Or use the **Resume vs Job** panel below to upload/paste and click Compare."
            ),
            "needs_input": True,
        }
