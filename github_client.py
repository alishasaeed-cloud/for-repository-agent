"""Unauthenticated GitHub public REST API client."""
import base64
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

API = "https://api.github.com"

class GitHubAPIError(RuntimeError):
    pass

def _session():
    s = requests.Session()
    s.headers.update({
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "RepoPilot-AI"
    })
    retry = Retry(total=3, backoff_factor=0.5,
                  status_forcelist=(500, 502, 503, 504),
                  allowed_methods=frozenset(["GET"]))
    s.mount("https://", HTTPAdapter(max_retries=retry))
    return s

def parse_repo_url(url: str):
    """Return owner/repo from a GitHub URL or owner/repo shorthand."""
    value = url.strip().rstrip("/")
    value = value.removesuffix(".git")
    if "github.com/" in value:
        value = value.split("github.com/", 1)[1]
    parts = [p for p in value.split("/") if p]
    if len(parts) < 2 or any(p in (".", "..") for p in parts[:2]):
        raise ValueError("Enter a valid public GitHub repository URL.")
    return parts[0], parts[1]

def _get(path):
    try:
        response = _session().get(f"{API}{path}", timeout=20)
    except requests.RequestException as exc:
        raise GitHubAPIError(f"GitHub connection failed: {exc}") from exc
    if response.status_code == 404:
        raise GitHubAPIError("Repository or resource not found. Check the URL and public access.")
    if response.status_code == 403:
        raise GitHubAPIError("GitHub rate limit reached. Please wait and try again.")
    if not response.ok:
        raise GitHubAPIError(f"GitHub API returned {response.status_code}: {response.text[:250]}")
    return response.json()

def get_repository(owner, repo):
    data = _get(f"/repos/{owner}/{repo}")
    return {
        "name": data.get("full_name"),
        "description": data.get("description") or "No description provided.",
        "stars": data.get("stargazers_count", 0),
        "forks": data.get("forks_count", 0),
        "open_issues": data.get("open_issues_count", 0),
        "owner": data.get("owner", {}).get("login", owner),
        "url": data.get("html_url"),
        "default_branch": data.get("default_branch", "main"),
        "created_at": data.get("created_at"),
        "updated_at": data.get("updated_at"),
        "license": (data.get("license") or {}).get("spdx_id", "Not specified"),
    }

def get_languages(owner, repo):
    return _get(f"/repos/{owner}/{repo}/languages")

def get_readme(owner, repo):
    data = _get(f"/repos/{owner}/{repo}/readme")
    raw = base64.b64decode(data.get("content", "")).decode("utf-8", errors="replace")
    return {"name": data.get("name", "README"), "content": raw, "html_url": data.get("html_url")}
