import streamlit as st

from config_store import load_config, save_config


def main():
    st.title("Settings")
    st.write("Configure Jira credentials and LLM provider settings.")

    config = load_config()

    jira_base_url = st.text_input("Jira Base URL", value=config.get("jira_base_url", ""))
    jira_email = st.text_input("Jira Email", value=config.get("jira_email", ""))
    jira_api_token = st.text_input("Jira API Token", value=config.get("jira_api_token", ""), type="password")
    llm_provider = st.selectbox("LLM Provider", ["ollama", "groq"], index=0 if config.get("llm_provider", "ollama") == "ollama" else 1)
    groq_api_key = st.text_input("Groq API Key", value=config.get("groq_api_key", ""), type="password")

    if st.button("Save Settings"):
        save_config({
            "jira_base_url": jira_base_url,
            "jira_email": jira_email,
            "jira_api_token": jira_api_token,
            "llm_provider": llm_provider,
            "groq_api_key": groq_api_key,
        })
        st.success("Settings saved.")


if __name__ == "__main__":
    main()
