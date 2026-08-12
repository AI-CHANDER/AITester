import json
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

CONFIG_PATH = Path(__file__).parent / "config_store.json"

DEFAULT_CONFIG = {
    "jira_base_url": "",
    "jira_email": "",
    "jira_api_token": "",
    "llm_provider": "ollama",
    "groq_api_key": "",
    "groq_model": "",
}

# Credentials may live in .env (excluded from VCS) instead of the JSON store.
ENV_FALLBACK = {
    "jira_base_url": "JIRA_URL",
    "jira_email": "JIRA_EMAIL",
    "jira_api_token": "JIRA_API_TOKEN",
    "groq_api_key": "GROQ_API_TOKEN",
    "groq_model": "GROQ_MODEL",
}


def load_config():
    config = DEFAULT_CONFIG.copy()
    if CONFIG_PATH.exists():
        try:
            with CONFIG_PATH.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (json.JSONDecodeError, OSError):
            data = {}
        config.update({k: v for k, v in data.items() if k in config})

    # Fill any empty values from the environment (e.g. .env file).
    for key, env_name in ENV_FALLBACK.items():
        if not config.get(key):
            env_value = os.getenv(env_name, "").strip().strip('"')
            if env_value:
                config[key] = env_value

    return config


def save_config(config):
    safe_config = {k: config.get(k, "") for k in DEFAULT_CONFIG}
    with CONFIG_PATH.open("w", encoding="utf-8") as fh:
        json.dump(safe_config, fh, indent=2)
