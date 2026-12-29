# RepoPilot AI

RepoPilot AI is a Streamlit chatbot dashboard powered by a CrewAI agent named
`RepositoryAnalystAgent` (the analyst role/goal) and Google's Gemini models. It
inspects **public** GitHub repositories using the unauthenticated GitHub REST API.

## Features

- Repository metadata: name, description, stars, forks, open issues and owner.
- Programming-language byte counts and percentage visualization.
- README retrieval, Base64 decoding and AI technical summary.
- Follow-up technical Q&A with recent conversation context.
- Agent activity panel showing tool executions.
- Session-based short-term memory.
- Optional MongoDB Atlas persistence for analyzed repositories and a last-repository preference.
- Gemini transient-error retries with exponential backoff and model fallback.
- No GitHub token or API key required for public repository reads.

## Project files

- `app.py` — Streamlit dashboard and session state.
- `agent.py` — CrewAI agent and Gemini retry/fallback handling.
- `tools.py` — three CrewAI GitHub tools.
- `github_client.py` — GitHub REST API client.
- `memory_store.py` — optional MongoDB Atlas storage.
- `requirements.txt` — dependencies.
- `README.md` — project and deployment guide.

## Requirements

Python 3.12 is recommended. A Google Gemini API key is required for AI answers.
Create one in [Google AI Studio](https://aistudio.google.com/app/apikey).
GitHub API access for public repositories is unauthenticated; GitHub's anonymous
rate limits still apply. MongoDB is optional.

## Run locally

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

Enter your Gemini API key in the app sidebar. To use MongoDB, paste a MongoDB
Atlas connection URI in the optional sidebar field. Leave it blank to run with
session-only memory.

For local environment variables, you may create a `.env` file (do not commit it):

```env
GEMINI_API_KEY=your_gemini_key
MONGODB_URI=your_mongodb_connection_uri
```

## Deploy using only your browser (GitHub + Streamlit Community Cloud)

1. Sign in to [GitHub](https://github.com/) and create a **new public repository**,
   for example `repopilot-ai`.
2. Open the new repository, choose **Add file → Upload files**, and upload the
   seven project files from this ZIP. Commit the upload to the `main` branch.
3. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub.
4. Choose **Create app**, select your `repopilot-ai` repository, branch `main`,
   and main file path `app.py`; then deploy.
5. In the deployed app, enter your Gemini API key in the sidebar. Do not put
   credentials in source code or commit a `.env` file.
6. Optional: for MongoDB Atlas, create a database user and cluster, allow network
   access according to Atlas guidance, and paste the connection URI into the
   app's optional MongoDB field.

### Recommended production secret handling

For a persistent deployment, open the app's **Manage app → Settings → Secrets**
area in Streamlit Community Cloud and add:

```toml
GEMINI_API_KEY = "your-gemini-key"
MONGODB_URI = "your-mongodb-uri"
```

The application reads `GEMINI_API_KEY` and `MONGODB_URI` from environment variables.
Never commit secrets to GitHub. The sidebar Gemini key field is a convenient
session-only alternative.

## Notes and limitations

- Only public repositories are supported; private repositories need authentication
  and are intentionally not requested.
- Anonymous GitHub requests have rate limits. Wait and retry if GitHub returns 403.
- Gemini model availability can vary by account and region. The app tries supported
  model candidates and retries transient 429/503/overload errors.
- MongoDB is optional. If unavailable or not configured, the app continues with
  Streamlit session state.
- Short-term chat history lives in the active Streamlit session and may reset when
  the session expires.
- The activity panel logs successful/failed tool invocations in the current session.
