"""CrewAI agent setup with Gemini retries and model fallbacks."""
import os
import time
from crewai import Agent, Crew, Process, Task, LLM
from tools import build_tools

MODEL_CANDIDATES = [
    "gemini/gemini-2.5-flash",
    "gemini/gemini-2.0-flash",
    "gemini/gemini-2.5-pro",
]

def _is_transient(exc):
    message = str(exc).lower()
    return any(x in message for x in ("503", "429", "resource_exhausted",
                                      "service unavailable", "rate limit",
                                      "overloaded", "temporarily unavailable"))

def _make_llm(api_key, model):
    return LLM(model=model, api_key=api_key, temperature=0.2,
               max_tokens=4096, timeout=90)

def run_agent(api_key: str, question: str, repository: str,
              conversation: str = "", analysis_mode=False):
    """Run the repository analyst with exponential backoff and model fallback."""
    os.environ["GEMINI_API_KEY"] = api_key
    tools = build_tools()
    task_description = f"""
Repository: {repository}
User request: {question}
Recent conversation context:
{conversation[-7000:] if conversation else "No previous conversation."}

Use the GitHub tools to verify facts. For an initial analysis, call all three tools:
repository metadata, language analyzer, and README reader. For follow-up questions,
use relevant tools whenever current repository facts or README details are needed.
Explain technical concepts clearly, distinguish verified facts from inference, and
never invent files, APIs, architecture, commands, or metrics. Cite the tool-derived
details in prose. If a tool reports an error, disclose it.
"""
    last_error = None
    for model in MODEL_CANDIDATES:
        for attempt in range(3):
            try:
                llm = _make_llm(api_key, model)
                agent = Agent(
                    role="Repository Analyst",
                    goal="Accurately inspect public GitHub repositories and explain their technical design.",
                    backstory="You are a careful senior software engineer who grounds answers in GitHub REST API evidence.",
                    tools=tools, llm=llm, verbose=False, allow_delegation=False,
                    max_iter=6
                )
                task = Task(description=task_description,
                            expected_output="A clear, structured technical answer grounded in repository tool results.",
                            agent=agent)
                crew = Crew(agents=[agent], tasks=[task], process=Process.sequential,
                            verbose=False)
                result = crew.kickoff()
                return str(result), model
            except Exception as exc:
                last_error = exc
                if _is_transient(exc):
                    if attempt < 2:
                        time.sleep(2 ** attempt)
                        continue
                    break
                # Non-transient errors should not be hidden by trying unrelated models.
                raise RuntimeError(f"Gemini/CrewAI error: {exc}") from exc
    raise RuntimeError(
        "Gemini is temporarily unavailable or rate-limited across the supported model "
        f"fallbacks. Please retry in a minute. Last error: {last_error}"
    )
