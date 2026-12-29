import os
import streamlit as st
import pandas as pd
import plotly.express as px
from dotenv import load_dotenv
import github_client
from agent import run_agent
from tools import reset_activity, get_activity
from memory_store import MongoMemory

load_dotenv()
st.set_page_config(page_title="RepoPilot AI", page_icon="🧭", layout="wide")

st.markdown("""
<style>
.stApp {background:#0d1117;color:#e6edf3}
section[data-testid="stSidebar"] {background:#161b22}
.block-container {padding-top:1.6rem;max-width:1500px}
.hero {padding:1.3rem 1.5rem;border:1px solid #30363d;border-radius:14px;
background:linear-gradient(120deg,#161b22,#1f2937);margin-bottom:1rem}
.hero h1 {margin:0;color:#f0f6fc}
.hero p {color:#8b949e;margin:.35rem 0 0}
.metric-card {background:#161b22;border:1px solid #30363d;border-radius:12px;
padding:1rem 1.1rem;min-height:100px}
.metric-label {color:#8b949e;font-size:.85rem}
.metric-value {font-size:1.65rem;font-weight:700;color:#f0f6fc}
.stButton>button {border-radius:8px;border:1px solid #30363d}
div[data-testid="stChatMessage"] {border:1px solid #30363d;border-radius:12px}
</style>
""", unsafe_allow_html=True)

if "messages" not in st.session_state: st.session_state.messages = []
if "repo_data" not in st.session_state: st.session_state.repo_data = None
if "languages" not in st.session_state: st.session_state.languages = {}
if "readme" not in st.session_state: st.session_state.readme = ""
if "repo_url" not in st.session_state: st.session_state.repo_url = ""
if "activity" not in st.session_state: st.session_state.activity = []
if "short_memory" not in st.session_state: st.session_state.short_memory = []

st.markdown('<div class="hero"><h1>🧭 RepoPilot AI</h1><p>Explore public GitHub repositories with an AI-powered technical analyst.</p></div>', unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## ⚙️ Configuration")
    gemini_key = st.text_input("Gemini API key", type="password",
        value=os.getenv("GEMINI_API_KEY", ""), help="Stored only in this Streamlit session; never hardcode it.")
    if gemini_key:
        st.success("API key entered")
    else:
        st.info("Add a Gemini API key to enable AI analysis.")
    st.caption("Get a key from Google AI Studio.")
    st.divider()
    st.markdown("### Optional long-term memory")
    mongo_uri = st.text_input("MongoDB Atlas URI", type="password",
        value=os.getenv("MONGODB_URI", ""), help="Optional. Leave blank to use session-only memory.")
    user_key = st.text_input("Memory profile label", value="default-user")
    if st.button("New Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.short_memory = []
        st.rerun()
    if st.button("Clear Analysis", use_container_width=True):
        st.session_state.repo_data = None
        st.session_state.languages = {}
        st.session_state.readme = ""
        st.session_state.repo_url = ""
        st.session_state.messages = []
        st.session_state.short_memory = []
        st.session_state.activity = []
        st.rerun()

memory = None
if mongo_uri:
    memory = MongoMemory(mongo_uri)
    if memory.enabled:
        st.sidebar.success("MongoDB connected")
    else:
        st.sidebar.warning("MongoDB unavailable; session memory is active.")

st.markdown("### Analyze a repository")
c1, c2 = st.columns([5, 1])
with c1:
    repo_input = st.text_input("GitHub repository URL", placeholder="https://github.com/owner/repository",
                               label_visibility="collapsed", key="repo_input")
with c2:
    analyze = st.button("Analyze Repository", type="primary", use_container_width=True)

if analyze:
    if not repo_input.strip():
        st.error("Enter a GitHub repository URL.")
    else:
        try:
            owner, repo = github_client.parse_repo_url(repo_input)
            with st.spinner("Fetching repository details, languages and README from GitHub..."):
                reset_activity()
                info = github_client.get_repository(owner, repo)
                langs = github_client.get_languages(owner, repo)
                readme_data = github_client.get_readme(owner, repo)
                st.session_state.repo_data = info
                st.session_state.languages = langs
                st.session_state.readme = readme_data["content"]
                st.session_state.repo_url = info["url"]
                st.session_state.messages = []
                st.session_state.short_memory = []
                st.session_state.activity = get_activity()
                # Direct dashboard fetches are also explicitly recorded.
                st.session_state.activity = [
                    {"tool":"Repository Info Tool","detail":f"GET /repos/{owner}/{repo}","status":"Success"},
                    {"tool":"Language Analyzer Tool","detail":f"GET /repos/{owner}/{repo}/languages","status":"Success"},
                    {"tool":"README Reader Tool","detail":f"GET /repos/{owner}/{repo}/readme","status":"Success"},
                ]
                if memory and memory.enabled:
                    memory.save_repository(user_key, info)
            st.success("Repository data loaded from GitHub.")
        except Exception as exc:
            st.error(str(exc))

info = st.session_state.repo_data
if info:
    st.markdown(f"## {info['name']}")
    st.caption(info["description"])
    st.markdown(f"[Open repository ↗]({info['url']})")
    cols = st.columns(4)
    for col, label, value in zip(cols, ["Stars","Forks","Open issues","Owner"],
                                 [f"{info['stars']:,}",f"{info['forks']:,}",f"{info['open_issues']:,}",info["owner"]]):
        with col:
            st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div></div>', unsafe_allow_html=True)
    st.write("")
    left, right = st.columns([1, 1.2])
    with left:
        st.markdown("### Programming languages")
        if st.session_state.languages:
            df = pd.DataFrame([{"Language":k,"Bytes":v} for k,v in st.session_state.languages.items()])
            df["Share"] = df["Bytes"] / df["Bytes"].sum() * 100
            fig = px.pie(df, names="Language", values="Bytes", hole=.58,
                         color_discrete_sequence=px.colors.qualitative.Safe)
            fig.update_layout(paper_bgcolor="#0d1117",plot_bgcolor="#0d1117",
                              font_color="#e6edf3",legend_title_text="")
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(df[["Language","Bytes","Share"]].assign(Share=lambda x:x.Share.round(1).astype(str)+"%"),
                         hide_index=True, use_container_width=True)
        else:
            st.info("GitHub did not report language data for this repository.")
    with right:
        st.markdown("### Repository details")
        st.write(f"**Default branch:** `{info['default_branch']}`")
        st.write(f"**License:** {info['license']}")
        st.write(f"**Created:** {str(info['created_at'])[:10]}")
        st.write(f"**Last updated:** {str(info['updated_at'])[:10]}")
        st.markdown("### README documentation")
        if st.session_state.readme:
            st.caption(f"{len(st.session_state.readme):,} characters fetched from GitHub.")
            with st.expander("View README (raw Markdown)", expanded=False):
                st.markdown(st.session_state.readme[:14000])
        else:
            st.info("No README was found.")

    st.divider()
    st.markdown("## 🤖 Ask RepositoryAnalystAgent")
    st.caption("Ask about architecture, setup, dependencies, code organization, or any documented behavior.")
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    prompt = st.chat_input("Ask a technical question about this repository...")
    if prompt:
        if not gemini_key:
            st.warning("Enter your Gemini API key in the sidebar to use the AI analyst.")
        else:
            st.session_state.messages.append({"role":"user","content":prompt})
            with st.chat_message("user"): st.markdown(prompt)
            context = "\n".join(f"{m['role']}: {m['content']}" for m in st.session_state.messages[-8:])
            with st.chat_message("assistant"):
                with st.spinner("RepositoryAnalystAgent is working..."):
                    try:
                        reset_activity()
                        answer, model = run_agent(gemini_key, prompt, st.session_state.repo_url, context)
                        st.markdown(answer)
                        st.caption(f"Powered by {model}")
                        st.session_state.messages.append({"role":"assistant","content":answer})
                        st.session_state.short_memory = st.session_state.messages[-12:]
                        st.session_state.activity = get_activity()
                        if memory and memory.enabled:
                            memory.save_preference(user_key, "last_repository", st.session_state.repo_url)
                    except Exception as exc:
                        st.error(str(exc))
                        st.session_state.messages.append({"role":"assistant","content":f"Error: {exc}"})
                        st.session_state.activity = get_activity()
    with st.expander("README technical summary", expanded=False):
        if st.button("Generate README summary"):
            if not gemini_key:
                st.warning("Enter your Gemini API key first.")
            else:
                try:
                    answer, model = run_agent(gemini_key,
                        "Summarize the README: purpose, features, installation, usage, dependencies, and important technical details.",
                        st.session_state.repo_url, analysis_mode=True)
                    st.markdown(answer)
                    st.caption(f"Powered by {model}")
                    st.session_state.activity = get_activity()
                except Exception as exc: st.error(str(exc))
else:
    st.info("Paste a public GitHub repository URL above and select **Analyze Repository** to begin.")

with st.sidebar:
    st.divider()
    st.markdown("### ⚡ Agent Activity")
    if st.session_state.activity:
        for item in st.session_state.activity[-12:]:
            st.markdown(f"**{item['tool']}**")
            st.caption(f"{item['status']} · {item['detail']}")
    else:
        st.caption("Tool executions will appear here after analysis or a chat question.")
    if memory and memory.enabled and info:
        st.markdown("### Recent repositories")
        for item in memory.recent_repositories(user_key):
            st.caption(item.get("name", "Repository"))
