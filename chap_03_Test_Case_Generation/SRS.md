# SRS — Jira Test Case Generator (Chapter 3)

**Software Requirements Specification**

| Field | Value |
|---|---|
| **Document** | SRS.md |
| **Chapter** | chap_03 — Jira Test Case Generator App |
| **Spec Source** | `src/finetune_prompt.md` (RICE-POT Prompt) |
| **Date** | 2026-08-11 |
| **Status** | Implemented & verified |

---

## 1. Introduction

### 1.1 Purpose
This document specifies the requirements and describes the implementation of the
**Jira Test Case Generator** — an internal QA productivity tool built in Chapter 3.
The app takes a single Jira ticket, fetches its details, and uses an LLM to generate a
structured test case draft, which is rendered back in a chat-style interface.

### 1.2 Scope
The system is a lightweight **two-screen Streamlit application**:

- **Screen 1 — Chat:** ChatGPT-style interface for sending natural-language requests
  (e.g. `create test cases for KAN-1`) and viewing generated test cases.
- **Screen 2 — Settings:** configuration screen for Jira credentials and LLM provider.

It is **not** a production SaaS product — no user management, no multi-tenancy, no
persistent test-case storage. It exists to turn one ticket into a test case draft with
minimal setup and no unnecessary abstraction.

### 1.3 Definitions / Acronyms

| Term | Meaning |
|---|---|
| **LLM** | Large Language Model |
| **Ollama** | Local LLM runtime (`http://localhost:11434`) |
| **Groq** | Hosted LLM API (`https://api.groq.com/openai/v1`) |
| **Jira REST API** | Atlassian Jira Cloud REST API v3 |
| **AC** | Acceptance Criteria |
| **SRS** | Software Requirements Specification |

---

## 2. Overall Description

### 2.1 Product Perspective
The tool is part of a tutorial/learning repository (`AITesterBlueprint`). It demonstrates
how to combine a **UI framework (Streamlit)**, a **ticketing API (Jira)**, a **local LLM
(Ollama)**, and a **hosted LLM fallback (Groq)** into one working flow.

### 2.2 Users
- **QA engineers** who need a first draft of test cases from a Jira ticket.
- **Learners** following the chapter to see prompt-driven app development.

### 2.3 Operating Environment
- Windows (verified on Python **3.14.7**).
- Python packages: `streamlit` (1.61.1), `requests`, `python-dotenv`.
- Optional local Ollama server with model `gemma3:1b` (no re-pull required — assumed present).
- Internet access for Jira Cloud and Groq.

### 2.4 Design Constraints
- **No hardcoded credentials** in source code — persisted via `.env` + `config_store.json`,
  both excluded from version control (`.gitignore`).
- **Groq is only called** when Ollama is unavailable or the user explicitly selects Groq.
- Minimal dependencies and no over-engineered abstractions; each module must be
  reviewable independently.

---

## 3. Technology Stack — "What We Used"

| Layer | Technology | Purpose |
|---|---|---|
| **UI framework** | **Streamlit** (`streamlit`, v1.61.1) | Two-screen web UI (multipage via `pages/`) |
| **HTTP client** | **requests** | Jira REST API + LLM API calls |
| **Config loading** | **python-dotenv** | Load credentials from `.env` |
| **Local LLM** | **Ollama** — model `gemma3:1b` | Default test-case generation backend |
| **Hosted LLM** | **Groq** — model `openai/gpt-oss-20b` | Fallback / explicit alternative backend |
| **Ticketing API** | **Jira Cloud REST API v3** (`/rest/api/3`) | Fetch ticket summary/description/AC |
| **Storage** | `config_store.json` (JSON) + `.env` | Persist Jira + Groq credentials, provider choice |
| **Language** | **Python 3.14** | Application code |

---

## 4. System Architecture

### 4.1 File Structure

```
chap_03/
├── Details                          # Original chapter brief (3-step flow)
├── SRS.md                           # This document
├── src/
│   ├── app.py                       # Main chat screen (entry point)
│   ├── pages/settings.py            # Settings screen (Streamlit multipage)
│   ├── config_store.py              # Read/write persisted settings
│   ├── jira_client.py               # Jira REST API client
│   ├── llm_client.py                # Ollama + Groq client with fallback
│   ├── templates/test_case_template.md  # Test case prompt template
│   ├── requirements.txt             # Python dependencies
│   ├── .env                         # Credentials (git-ignored)
│   ├── config_store.json            # Persisted settings (git-ignored)
│   └── .gitignore                   # Excludes secrets from VCS
└── templates/                       # (reserved; active templates live in src/templates)
```

### 4.2 Module Responsibilities

| Module | Responsibility |
|---|---|
| **`app.py`** | Chat UI, ticket-key extraction, orchestrates Jira fetch → template merge → LLM call → render. Includes Ollama/Groq health-check buttons. |
| **`pages/settings.py`** | Form to edit/save Jira URL, email, API token, LLM provider, Groq key. |
| **`config_store.py`** | `load_config()` / `save_config()` over JSON; falls back to `.env` for empty values. |
| **`jira_client.py`** | `JiraClient.get_issue(key)` — Basic-auth fetch; renders Atlassian Document Format (ADF) description/AC into plain text. |
| **`llm_client.py`** | `LLMClient.generate(prompt)` — tries Ollama first, falls back to Groq; anti-hallucination prompt wrapper; `check_ollama()` / `check_groq()`. |

### 4.3 Data Flow

```
User types "create test cases for KAN-1"
        │
        ▼
[app.py] extract_issue_key()  →  "KAN-1"
        │
        ▼
[config_store.py] load_config()  →  Jira creds + provider + Groq key
        │
        ▼
[jira_client.py] GET https://{jira_url}/rest/api/3/issue/KAN-1
        │  (Basic auth: email : API token)
        ▼
Issue data  { key, summary, description, acceptance_criteria }
        │
        ▼
[app.py] format_prompt(template, issue)  →  merged prompt
        │
        ▼
[llm_client.py] provider == "ollama" ?
        │
        ├── YES → POST http://localhost:11434/v1/completions (gemma3:1b)
        │          └─ on failure → fall back to Groq (if key present)
        └── NO  → POST https://api.groq.com/openai/v1/responses (or /chat/completions)
        │
        ▼
Test case draft text  →  rendered in chat pane
```

---

## 5. Functional Requirements

### FR-1 — Chat Screen
- The app shows a text input box and a **Send** button.
- Typing a request like `create test cases for KAN-1` and clicking **Send** runs the
  end-to-end flow.
- Responses appear in the chat pane (chat history preserved across reruns via
  `st.session_state`).

### FR-2 — Settings Screen
- Editable fields: **Jira URL**, **Jira Email**, **Jira API Token** (password field),
  **LLM Provider** (`ollama` / `groq`), **Groq API Key** (password field).
- **Save Settings** persists values to `config_store.json`.

### FR-3 — Ticket Key Parsing
- The message is scanned for a Jira key pattern `[A-Z0-9]+-[0-9]+`.
- If none is found, the app shows a clear error instead of calling APIs.

### FR-4 — Jira Ticket Fetch
- Uses stored credentials (Basic auth: `email:api_token` base64-encoded).
- Fetches `summary`, `description`, and acceptance criteria via Jira REST API v3.
- Description / AC in **Atlassian Document Format (ADF)** are rendered to plain text
  (paragraphs, headings, bullet/ordered lists).

### FR-5 — Template & Prompt Building
- Loads `templates/test_case_template.md`.
- Replaces `{{issue_key}}`, `{{summary}}`, `{{description}}`, `{{acceptance_criteria}}`.
- Missing template → user-facing error message.

### FR-6 — LLM Generation with Fallback
- **Default provider: Ollama** (model `gemma3:1b`, local endpoint, no model re-download).
- If Ollama is unavailable **and** a Groq key exists → automatically fall back to Groq.
- If the user explicitly selected Groq → call Groq directly, never Ollama.
- Prompts are wrapped with anti-hallucination rules (answer only from context; say
  "I do not know" when unsure; prefer JSON `{answer, sources}`).
- Groq `responses`-style output is parsed correctly (reasoning text skipped, answer
  content extracted).

### FR-7 — Result Rendering
- If the model returns JSON with an `answer` key, it is rendered plus any `sources`.
- Otherwise the raw text is shown.

### FR-8 — Health Checks
- **Check Ollama** and **Check Groq** buttons call the respective backend and show
  availability status.

---

## 6. Non-Functional Requirements

### NFR-1 — Security
- No credentials hardcoded in source.
- Credentials live in `.env` / `config_store.json`, both ignored by git (`.gitignore`).
- Groq key never called unless provider is Groq or Ollama fails with a key present.

### NFR-2 — Usability
- Blocking Jira + LLM work is wrapped in a **spinner** so the UI gives feedback.
- Clear error messages for: missing ticket key, incomplete Jira credentials,
  missing template, upstream API failures.

### NFR-3 — Performance
- HTTP timeouts: Ollama/Groq calls 30s; health checks 10s.
- Lightweight, no database; JSON config store is fast.

### NFR-4 — Maintainability
- Single responsibility per module; modules importable and testable independently.
- No unnecessary abstractions.

---

## 7. Configuration

### 7.1 `.env` Keys (source of truth for credentials)

| Key | Example | Purpose |
|---|---|---|
| `JIRA_EMAIL` | `jira_cshekher007@hotmail.com` | Jira login email |
| `JIRA_URL` | `jiracshekher007.atlassian.net` | Jira site (host only, no scheme) |
| `JIRA_API_TOKEN` | `ATATT3xFfGF0…` | Jira API token (generated in Atlassian account) |
| `OLLAMA_URL` | `http://localhost:11434` | Local Ollama server |
| `OLLAMA_MODEL` | `gemma3:1b` | Default Ollama model |
| `GROQ_API_TOKEN` | `gsk_…` | Groq API key |
| `GROQ_MODEL` | `openai/gpt-oss-20b` | Default Groq model |

### 7.2 Config Store Behavior
- `config_store.py` loads `config_store.json`, then fills any empty fields from `.env`.
- This means credentials can live **either** in `.env` or in Settings — the app works
  with both, with `.env` as the canonical fallback.

---

## 8. Known Issues & Lessons Learned (Development Log)

| # | Issue | Root Cause | Fix |
|---|---|---|---|
| 1 | Model IDs contained literal quote chars | `.env` values written as `"gemma3:1b"` — dotenv keeps quotes | Removed quotes in `.env` + `.strip('"')` in code |
| 2 | Ollama used wrong default model (`gpt-3o`) | Hardcoded fallback, env var ignored | Wire `OLLAMA_MODEL` / default `gemma3:1b` into client |
| 3 | App defaulted to Groq | `config_store.json` had `llm_provider: "groq"` | Reset default to `ollama` (per spec) |
| 4 | Groq output returned raw JSON dump | `/responses` API returns `reasoning_text` entries first; extractor only read `output[0].content` | Skip reasoning entries, concatenate answer content |
| 5 | `KAN-1` 404 | **Wrong Jira site** configured (`bugzz.atlassian.net`) | Set `JIRA_URL` to `jiracshekher007.atlassian.net` |
| 6 | `myself` → 401 (even after URL fix) | API token invalid / expired; one token was two concatenated values | User supplied fresh token; verified `myself` → 200 |
| 7 | No feedback during long calls | Send handler was synchronous with no spinner | Wrapped flow in `st.spinner` |

### Verification Summary
- All modules import and compile under Python 3.14.
- `load_config()` resolves provider `ollama`, model `gemma3:1b`, and credentials.
- Jira auth verified live: `GET /rest/api/3/myself` → **200**; `GET /rest/api/3/issue/KAN-1` → **200**.
- Full pipeline verified headlessly: fetch KAN-1 → template merge → LLM generation (2.8k chars of test cases).
- App serves HTTP 200 on `http://localhost:8501` with both screens.

---

## 9. Setup & Running

```bash
cd chap_03/src

# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure credentials in .env (and/or via the Settings screen)
#    JIRA_EMAIL, JIRA_URL, JIRA_API_TOKEN, GROQ_API_TOKEN, ...

# 3. Ensure local Ollama is running with gemma3:1b (optional; falls back to Groq)
#    ollama serve   (model gemma3:1b already pulled)

# 4. Run the app
python -m streamlit run app.py
# → open http://localhost:8501
```

---

## 10. Future Enhancements (Out of Scope)

- Export generated test cases to CSV/Excel or a test-management tool (Jira Xray/Zephyr).
- Persist chat history across sessions.
- Support Jira Server/Data Center API v2 in addition to Cloud v3.
- Configurable prompt templates via the UI.
- Batch generation for multiple ticket keys in one request.
