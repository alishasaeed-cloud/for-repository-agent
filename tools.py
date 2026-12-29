"""CrewAI tools wrapping the three real GitHub REST API operations."""
from typing import Type
from pydantic import BaseModel, Field
from crewai.tools import BaseTool
import github_client

_ACTIVITY = []

def reset_activity():
    _ACTIVITY.clear()

def get_activity():
    return list(_ACTIVITY)

def _record(name, detail, status):
    _ACTIVITY.append({"tool": name, "detail": detail, "status": status})

class RepoInput(BaseModel):
    repository: str = Field(..., description="GitHub repository in owner/repo format")

class RepositoryInfoTool(BaseTool):
    name: str = "Repository Info Tool"
    description: str = "Fetch repository name, description, stars, forks, open issues and owner from GitHub."
    args_schema: Type[BaseModel] = RepoInput
    def _run(self, repository: str) -> str:
        try:
            owner, repo = github_client.parse_repo_url(repository)
            result = github_client.get_repository(owner, repo)
            _record(self.name, f"GET /repos/{owner}/{repo}", "Success")
            return str(result)
        except Exception as exc:
            _record(self.name, repository, f"Failed: {exc}")
            return f"Repository information error: {exc}"

class LanguageAnalyzerTool(BaseTool):
    name: str = "Language Analyzer Tool"
    description: str = "Retrieve programming languages and their byte counts from GitHub. Explain proportions where possible."
    args_schema: Type[BaseModel] = RepoInput
    def _run(self, repository: str) -> str:
        try:
            owner, repo = github_client.parse_repo_url(repository)
            data = github_client.get_languages(owner, repo)
            total = sum(data.values()) or 1
            result = [{"language": k, "bytes": v, "percent": round(v * 100 / total, 2)}
                      for k, v in sorted(data.items(), key=lambda x: x[1], reverse=True)]
            _record(self.name, f"GET /repos/{owner}/{repo}/languages", "Success")
            return str(result)
        except Exception as exc:
            _record(self.name, repository, f"Failed: {exc}")
            return f"Language analysis error: {exc}"

class ReadmeReaderTool(BaseTool):
    name: str = "README Reader Tool"
    description: str = "Fetch and decode the repository README from GitHub. Return its text for technical summarization."
    args_schema: Type[BaseModel] = RepoInput
    def _run(self, repository: str) -> str:
        try:
            owner, repo = github_client.parse_repo_url(repository)
            data = github_client.get_readme(owner, repo)
            _record(self.name, f"GET /repos/{owner}/{repo}/readme", "Success")
            content = data["content"]
            if len(content) > 18000:
                content = content[:18000] + "\n\n[README truncated for context]"
            return f"README: {data['name']}\nSource: {data['html_url']}\n\n{content}"
        except Exception as exc:
            _record(self.name, repository, f"Failed: {exc}")
            return f"README retrieval error: {exc}"

def build_tools():
    return [RepositoryInfoTool(), LanguageAnalyzerTool(), ReadmeReaderTool()]
