import base64
import re
import shutil
import subprocess
from pathlib import Path
import requests
from config import BASE_DIR, GITHUB_TOKEN, WORKSPACE_DIR
from utils.scores import compute_repo_health_score

CLONE_ROOT = WORKSPACE_DIR / "repos"

IGNORE_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__",
    ".pytest_cache", "dist", "build", ".mypy_cache", ".idea",
}
KEY_FILES = (
    "README.md", "readme.md", "LICENSE", "LICENSE.md",
    ".gitignore", "requirements.txt", "pyproject.toml",
    "package.json", "setup.py", "Dockerfile", "Makefile",
    ".env.example", "CONTRIBUTING.md",
)
MAX_SNIPPET_CHARS = 2500


class GitHubTool:
    def _headers(self) -> dict:
        headers = {"Accept": "application/vnd.github+json"}
        if GITHUB_TOKEN:
            headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
        return headers

    def parse_repo_ref(self, text: str) -> str | None:
        if not text:
            return None
        text = text.strip()
        m = re.search(
            r"github\.com[/:]([\w.-]+)/([\w.-]+?)(?:\.git)?(?:[/\s#?]|$)",
            text,
            re.I,
        )
        if m:
            return f"{m.group(1)}/{m.group(2).rstrip('.')}"
        m = re.search(r"\b([\w.-]+)/([\w.-]+)\b", text)
        if m and "://" not in text:
            return f"{m.group(1)}/{m.group(2)}"
        return None

    def list_user_repos(self):
        if not GITHUB_TOKEN:
            return {"error": "GITHUB_TOKEN missing"}
        r = requests.get(
            "https://api.github.com/user/repos",
            headers=self._headers(),
            params={"per_page": 30, "sort": "updated"},
            timeout=15,
        )
        if r.status_code >= 400:
            return {"error": f"GitHub API error: {r.status_code}"}
        return r.json()

    def fetch_remote_repo(self, owner: str, repo: str) -> dict:
        base = f"https://api.github.com/repos/{owner}/{repo}"
        r = requests.get(base, headers=self._headers(), timeout=15)
        if r.status_code == 404:
            return {"error": f"Repository not found: {owner}/{repo}"}
        if r.status_code >= 400:
            return {"error": f"GitHub API error: {r.status_code}"}

        meta = r.json()
        root = requests.get(
            f"{base}/contents",
            headers=self._headers(),
            timeout=15,
        )
        root_items = []
        if root.status_code == 200:
            root_items = [
                {"name": i.get("name"), "type": i.get("type")}
                for i in root.json()
                if isinstance(i, dict)
            ]

        return {
            "source": "github",
            "full_name": meta.get("full_name"),
            "description": meta.get("description") or "",
            "language": meta.get("language"),
            "stars": meta.get("stargazers_count"),
            "forks": meta.get("forks_count"),
            "open_issues": meta.get("open_issues_count"),
            "default_branch": meta.get("default_branch"),
            "has_issues": meta.get("has_issues"),
            "license": (meta.get("license") or {}).get("spdx_id"),
            "topics": meta.get("topics") or [],
            "homepage": meta.get("homepage"),
            "root_items": root_items,
            "html_url": meta.get("html_url"),
        }

    def _default_local_path(self) -> Path:
        if WORKSPACE_DIR.exists() and any(WORKSPACE_DIR.iterdir()):
            return WORKSPACE_DIR
        return BASE_DIR

    def _walk_repo(self, base: Path) -> dict:
        file_counts: dict[str, int] = {}
        total_files = 0
        top_level: list[str] = []
        key_snippets: dict[str, str] = {}
        large_files: list[str] = []
        has_tests = False

        for child in sorted(base.iterdir(), key=lambda p: p.name.lower()):
            if child.name in IGNORE_DIRS:
                continue
            top_level.append(f"{child.name}/" if child.is_dir() else child.name)

        for path in base.rglob("*"):
            if not path.is_file():
                continue
            parts = path.relative_to(base).parts
            if any(p in IGNORE_DIRS for p in parts):
                continue

            total_files += 1
            ext = path.suffix.lower() or "<no-ext>"
            file_counts[ext] = file_counts.get(ext, 0) + 1

            rel = str(path.relative_to(base)).replace("\\", "/")
            low = rel.lower()
            if "test" in low or low.startswith("tests/"):
                has_tests = True

            if path.stat().st_size > 500_000:
                large_files.append(rel)

            name = path.name
            if name in KEY_FILES and name not in key_snippets:
                try:
                    text = path.read_text(encoding="utf-8", errors="ignore")
                    key_snippets[name] = text[:MAX_SNIPPET_CHARS]
                except OSError:
                    pass

        top_types = sorted(file_counts.items(), key=lambda x: x[1], reverse=True)[:8]
        return {
            "total_files": total_files,
            "top_file_types": ", ".join(f"{e}: {c}" for e, c in top_types),
            "top_level": top_level[:40],
            "key_snippets": key_snippets,
            "large_files": large_files[:10],
            "has_tests": has_tests,
        }

    def _rule_based_fixes(self, facts: dict) -> list[str]:
        fixes = []
        checks = facts.get("checks") or {}

        if not checks.get("has_readme"):
            fixes.append("Add a README.md with project overview, setup, usage, and license.")
        elif checks.get("readme_lines", 0) < 8:
            fixes.append("Expand README.md with install steps, examples, and contribution notes.")

        if not checks.get("has_license"):
            fixes.append("Add a LICENSE file (MIT, Apache-2.0, etc.) to clarify usage rights.")

        if not checks.get("has_gitignore"):
            fixes.append("Add .gitignore for your stack (Python, Node, IDE artifacts).")

        if not checks.get("has_dependency_file"):
            if checks.get("has_notebook") and checks.get("has_readme"):
                fixes.append(
                    "Add requirements.txt (e.g. numpy, pandas, scikit-learn) — "
                    "install steps in README are not enough for reproducible runs."
                )
            else:
                fixes.append("Add requirements.txt, pyproject.toml, or package.json listing dependencies.")

        if not checks.get("has_tests"):
            fixes.append("Add a tests/ directory or test_*.py files with pytest/unittest coverage.")

        if not checks.get("has_ci"):
            fixes.append("Add GitHub Actions workflow under .github/workflows/ for CI.")

        if not checks.get("has_env_example") and checks.get("may_use_secrets"):
            fixes.append("Add .env.example documenting required environment variables (never commit .env).")

        if checks.get("env_committed"):
            fixes.append("Remove .env from the repo and rotate any exposed secrets immediately.")

        if facts.get("large_files"):
            fixes.append(
                "Large files detected — use Git LFS or exclude build artifacts from version control."
            )

        if facts.get("source") == "github" and not facts.get("description"):
            fixes.append("Set a GitHub repository description and topics for discoverability.")

        if facts.get("open_issues", 0) and facts.get("open_issues", 0) > 20:
            fixes.append("Triage open issues: label, close stale items, document known limitations.")

        return fixes

    def _local_checks(self, base: Path, walk: dict) -> dict:
        readme = base / "README.md"
        if not readme.exists():
            readme = next(base.glob("[Rr][Ee][Aa][Dd][Mm][Ee]*"), None)

        readme_lines = 0
        if readme and readme.is_file():
            readme_lines = len(readme.read_text(encoding="utf-8", errors="ignore").splitlines())

        dep_names = {"requirements.txt", "pyproject.toml", "package.json", "Pipfile", "go.mod"}
        top_names = {p.rstrip("/") for p in walk.get("top_level", [])}

        return {
            "has_readme": readme is not None and readme.exists(),
            "readme_lines": readme_lines,
            "has_license": any((base / n).exists() for n in ("LICENSE", "LICENSE.md", "LICENSE.txt")),
            "has_gitignore": (base / ".gitignore").exists(),
            "has_dependency_file": bool(dep_names & top_names)
            or any((base / n).exists() for n in dep_names),
            "has_tests": walk.get("has_tests", False),
            "has_ci": (base / ".github" / "workflows").exists()
            and any((base / ".github" / "workflows").glob("*.yml")),
            "has_env_example": (base / ".env.example").exists(),
            "env_committed": (base / ".env").exists(),
            "may_use_secrets": (base / ".env.example").exists() or "api" in str(walk.get("key_snippets", "")).lower(),
        }

    def analyze_local_repo(self, repo_path: str | None = None) -> dict:
        base = Path(repo_path) if repo_path else self._default_local_path()
        base = base.resolve()
        if not base.exists():
            return {"error": f"Local repository path not found: {base}"}

        walk = self._walk_repo(base)
        checks = self._local_checks(base, walk)

        facts = {
            "source": "local",
            "repo_name": base.name,
            "path": str(base),
            "is_git_repo": (base / ".git").exists(),
            "checks": checks,
            **walk,
        }
        facts["suggested_fixes"] = self._rule_based_fixes(facts)
        facts["health"] = compute_repo_health_score(facts)
        return facts

    def _fetch_remote_readme_lines(self, owner: str, repo: str) -> int:
        try:
            r = requests.get(
                f"https://api.github.com/repos/{owner}/{repo}/readme",
                headers=self._headers(),
                timeout=15,
            )
            if r.status_code != 200:
                return 0
            raw = r.json().get("content", "")
            text = base64.b64decode(raw).decode("utf-8", errors="ignore")
            return len(text.splitlines())
        except Exception:
            return 0

    def analyze_remote_repo(self, owner: str, repo: str) -> dict:
        remote = self.fetch_remote_repo(owner, repo)
        if remote.get("error"):
            return remote

        names = {i["name"] for i in remote.get("root_items", []) if i.get("name")}
        has_readme = "README.md" in names or "readme.md" in names
        readme_lines = self._fetch_remote_readme_lines(owner, repo) if has_readme else 0
        has_notebook = any(n.endswith(".ipynb") for n in names)
        checks = {
            "has_readme": has_readme,
            "readme_lines": readme_lines,
            "has_license": bool(remote.get("license")) or "LICENSE" in names,
            "has_gitignore": ".gitignore" in names,
            "has_dependency_file": bool(
                names & {"requirements.txt", "pyproject.toml", "package.json", "go.mod", "environment.yml"}
            ),
            "has_tests": bool(names & {"tests", "test"}) or any(
                n.startswith("test_") and n.endswith(".py") for n in names
            ),
            "has_ci": ".github" in names,
            "has_env_example": ".env.example" in names,
            "env_committed": ".env" in names,
            "has_notebook": has_notebook,
        }

        facts = {
            **remote,
            "repo_name": repo,
            "checks": checks,
            "top_level": [i["name"] for i in remote.get("root_items", [])],
        }
        facts["suggested_fixes"] = self._rule_based_fixes(facts)
        facts["health"] = compute_repo_health_score(facts)
        return facts

    def clone_repo(self, repo_ref: str) -> dict:
        parsed = self.parse_repo_ref(repo_ref)
        if not parsed:
            return {"error": "Invalid repository URL or owner/repo."}

        owner, repo = parsed.split("/", 1)
        CLONE_ROOT.mkdir(parents=True, exist_ok=True)
        dest = CLONE_ROOT / f"{owner}_{repo}"
        url = f"https://github.com/{owner}/{repo}.git"

        if dest.exists():
            try:
                shutil.rmtree(dest)
            except OSError as e:
                return {"error": f"Could not remove existing clone: {e}"}

        try:
            proc = subprocess.run(
                ["git", "clone", "--depth", "1", url, str(dest)],
                capture_output=True,
                text=True,
                timeout=120,
            )
        except FileNotFoundError:
            return {"error": "git is not installed. Install Git to clone repositories."}
        except subprocess.TimeoutExpired:
            return {"error": "Git clone timed out."}

        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "clone failed").strip()
            return {"error": f"Git clone failed: {err}"}

        return {
            "cloned": True,
            "full_name": f"{owner}/{repo}",
            "path": str(dest),
            "url": f"https://github.com/{owner}/{repo}",
        }

    def clone_and_analyze(self, repo_ref: str) -> dict:
        clone = self.clone_repo(repo_ref)
        if clone.get("error"):
            return clone
        facts = self.analyze_local_repo(clone["path"])
        if facts.get("error"):
            return facts
        facts["clone"] = clone
        return facts

    def analyze(self, repo_ref: str | None = None, local_path: str | None = None) -> dict:
        if local_path:
            return self.analyze_local_repo(local_path)

        parsed = self.parse_repo_ref(repo_ref or "")
        if parsed:
            owner, repo = parsed.split("/", 1)
            return self.analyze_remote_repo(owner, repo)

        return self.analyze_local_repo()

    def summarize_local_repo(self, repo_path: str = None):
        facts = self.analyze_local_repo(repo_path)
        if facts.get("error"):
            return facts

        checks = facts.get("checks", {})
        return {
            "result": (
                f"Local repo '{facts['repo_name']}' summary: {facts['total_files']} files. "
                f"Top types: {facts.get('top_file_types', 'n/a')}. "
                f"README: {checks.get('has_readme')}. Git: {facts.get('is_git_repo')}."
            ),
            **facts,
        }
