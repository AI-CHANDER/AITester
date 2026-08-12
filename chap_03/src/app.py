import re
from pathlib import Path

import streamlit as st

from config_store import load_config
from jira_client import JiraClient
from llm_client import LLMClient

TEMPLATE_PATH = Path(__file__).parent / "templates" / "test_case_template.md"


def load_template() -> str:
    if not TEMPLATE_PATH.exists():
        return ""
    return TEMPLATE_PATH.read_text(encoding="utf-8")


def format_prompt(template: str, issue_data: dict) -> str:
    return (
        template
        .replace("{{issue_key}}", issue_data.get("key", ""))
        .replace("{{summary}}", issue_data.get("summary", ""))
        .replace("{{description}}", issue_data.get("description", ""))
        .replace("{{acceptance_criteria}}", issue_data.get("acceptance_criteria", ""))
    )


def extract_issue_key(text: str) -> str:
    match = re.search(r"([A-Z0-9]+-[0-9]+)", text)
    return match.group(1) if match else ""


def init_session_state():
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "error" not in st.session_state:
        st.session_state.error = ""
    if "response" not in st.session_state:
        st.session_state.response = ""


def display_sidebar(config: dict):
    st.sidebar.title("Configuration")
    st.sidebar.write("Use the Settings page to store Jira and Groq credentials.")
    st.sidebar.markdown(f"**Jira Base URL:** {config.get('jira_base_url', '') or 'Not configured'}")
    st.sidebar.markdown(f"**LLM Provider:** {config.get('llm_provider', 'ollama').title()}")
    st.sidebar.markdown(f"**Groq Key:** {'Configured' if config.get('groq_api_key') else 'Missing'}")
    if not config.get("jira_base_url") or not config.get("jira_email") or not config.get("jira_api_token"):
        st.sidebar.warning("Jira credentials are incomplete. Open Settings and save valid values.")


def run_chat():
    st.title("Jira Test Case Generator")
    st.write("Generate QA test cases for a Jira ticket using Ollama or Groq.")

    config = load_config()
    display_sidebar(config)

    issue_request = st.text_input("Request", key="request_input")
    status_container = st.empty()

    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        if st.button("Check Ollama"):
            try:
                llm = LLMClient(provider="ollama", groq_api_key=config.get("groq_api_key", ""))
                result = llm.check_ollama()
                status_container.success(result)
            except Exception as exc:
                status_container.error(f"Ollama check failed: {exc}")

    with col2:
        if st.button("Check Groq"):
            try:
                llm = LLMClient(provider="groq", groq_api_key=config.get("groq_api_key", ""))
                result = llm.check_groq()
                status_container.success(result)
            except Exception as exc:
                status_container.error(f"Groq check failed: {exc}")

    with col3:
        if st.button("Send"):
            st.session_state.error = ""
            st.session_state.response = ""
            issue_key = extract_issue_key(issue_request)
            if not issue_key:
                st.session_state.error = "Could not detect a Jira ticket key in the request."
            elif not config.get("jira_base_url") or not config.get("jira_email") or not config.get("jira_api_token"):
                st.session_state.error = "Jira credentials are incomplete. Open Settings and save valid values."
            else:
                try:
                    with st.spinner(f"Fetching {issue_key} and generating test cases…"):
                        jira = JiraClient(
                            base_url=config["jira_base_url"],
                            email=config["jira_email"],
                            api_token=config["jira_api_token"],
                        )
                        issue_data = jira.get_issue(issue_key)
                        template = load_template()
                        if not template:
                            st.session_state.error = "Test case template not found in /templates."
                        else:
                            prompt = format_prompt(template, issue_data)
                            llm = LLMClient(provider=config.get("llm_provider", "ollama"), groq_api_key=config.get("groq_api_key", ""))
                            raw = llm.generate(prompt)
                            st.session_state.response = raw
                            st.session_state.chat_history.append({"request": issue_request, "response": st.session_state.response})
                except Exception as exc:
                    st.session_state.error = f"Error: {str(exc)}"

    if st.session_state.error:
        st.error(st.session_state.error)

    if st.session_state.chat_history:
        for item in st.session_state.chat_history:
            st.markdown(f"**You:** {item['request']}")
            st.markdown(item["response"])
            st.divider()

    elif st.session_state.response:
        st.markdown(st.session_state.response)


def main():
    init_session_state()
    run_chat()


if __name__ == "__main__":
    main()
