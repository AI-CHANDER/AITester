import json
import os
import re
from pathlib import Path
import requests
from typing import Optional
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

# endpoints
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/") + "/v1/completions"
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:1b").strip().strip('"')
GROQ_BASE_URL = os.getenv("GROQ_URL") or os.getenv("GROQ_URL_CHATS") or os.getenv("GROQ_API_URL") or "https://api.groq.com/openai/v1"
GROQ_BASE_URL = GROQ_BASE_URL.rstrip("/")
if GROQ_BASE_URL.endswith("/responses"):
    GROQ_RESPONSES_URL = GROQ_BASE_URL
    GROQ_CHAT_URL = GROQ_BASE_URL.rsplit("/responses", 1)[0] + "/chat/completions"
elif GROQ_BASE_URL.endswith("/chat/completions"):
    GROQ_CHAT_URL = GROQ_BASE_URL
    GROQ_RESPONSES_URL = GROQ_BASE_URL.rsplit("/chat/completions", 1)[0] + "/responses"
else:
    GROQ_RESPONSES_URL = f"{GROQ_BASE_URL}/responses"
    GROQ_CHAT_URL = f"{GROQ_BASE_URL}/chat/completions"


class LLMClient:
    """Lightweight LLM client with anti-hallucination wrappers.

    Behavior:
    - Prefers Groq when provider='groq' and a GROQ model is configured.
    - Wraps prompts with strict rules: no guessing, return 'I do not know' when unsure, include sources where possible.
    - Attempts Ollama first unless provider is explicitly 'groq'.
    """

    def __init__(self, provider: str = "ollama", groq_api_key: str = ""):
        self.provider = provider.lower().strip()
        self.groq_api_key = (groq_api_key or os.getenv("GROQ_API_TOKEN") or "").strip()
        self.default_groq_model = os.getenv("GROQ_MODEL", "").strip().strip('"')
        self.default_ollama_model = OLLAMA_MODEL

    def _wrap_with_rules(self, prompt: str) -> str:
        rules = (
            "You are a factual assistant. Follow these rules exactly:\n"
            "1) Answer only from the provided context and explicit facts.\n"
            "2) If information is uncertain or not present, respond with 'I do not know'.\n"
            "3) Do not fabricate or invent details.\n"
            "4) Never output JSON. Answer in plain text or Markdown only.\n"
            "Now, respond to the user's request below."
        )
        return f"{rules}\n\n{prompt}"

    def generate(self, prompt: str, model: Optional[str] = None) -> str:
        wrapped = self._wrap_with_rules(prompt)

        if self.provider == "groq":
            model = (model or self.default_groq_model or "openai/gpt-oss-20b").strip()
            return self._call_groq(wrapped, model)

        # try Ollama first, fall back to Groq if available
        model = (model or self.default_ollama_model or "gemma3:1b").strip()
        try:
            return self._call_ollama(wrapped, model)
        except Exception:
            if self.groq_api_key:
                return self._call_groq(wrapped, self.default_groq_model or "openai/gpt-oss-20b")
            raise

    def check_ollama(self, model: str = "") -> str:
        model = (model or self.default_ollama_model or "gemma3:1b").strip()
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "Provide only a single-line 'pong' response."},
                {"role": "user", "content": "ping"},
            ],
            "max_tokens": 1,
            "temperature": 0,
        }
        response = requests.post(OLLAMA_URL, json=payload, timeout=10)
        response.raise_for_status()
        return "Ollama is available"

    def check_groq(self, model: str = "") -> str:
        if not self.groq_api_key:
            raise ValueError("Groq API key is required for health checks.")

        print(f"Groq health check using GROQ_URL={GROQ_BASE_URL}")
        print(f"Resolved endpoints: responses={GROQ_RESPONSES_URL}, chat={GROQ_CHAT_URL}")

        try:
            self._call_groq("ping", model or self.default_groq_model or "openai/gpt-oss-20b")
            return (
                "Groq is available. "
                f"responses={GROQ_RESPONSES_URL}, chat={GROQ_CHAT_URL}"
            )
        except requests.HTTPError as exc:
            response = exc.response
            if response is not None:
                if response.status_code in (401, 403):
                    raise ValueError("Groq API key is invalid or unauthorized.") from exc
                if response.status_code == 404:
                    raise RuntimeError(
                        "Groq endpoint not found. Verify the Groq API URL. "
                        f"Checked responses={GROQ_RESPONSES_URL} and chat={GROQ_CHAT_URL}"
                    ) from exc
            raise

    def _call_groq(self, prompt: str, model: str, endpoint: str = "responses") -> str:
        if not self.groq_api_key:
            raise ValueError("Groq API key is required for Groq requests.")

        if endpoint == "responses":
            url = GROQ_RESPONSES_URL
            payload = {
                "model": model,
                "input": prompt,
                "temperature": 0.0,
                "max_output_tokens": 4096,
            }
        else:
            url = GROQ_CHAT_URL
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.0,
                "max_tokens": 4096,
            }

        headers = {
            "Authorization": f"Bearer {self.groq_api_key}",
            "Content-Type": "application/json",
        }

        response = requests.post(url, json=payload, headers=headers, timeout=30)

        if response.status_code == 404 and endpoint == "responses":
            return self._call_groq(prompt, model, endpoint="chat")

        if response.status_code == 400 and endpoint == "responses":
            body_text = response.text.lower()
            if "unknown field" in body_text or "messages" in body_text:
                return self._call_groq(prompt, model, endpoint="chat")

        response.raise_for_status()
        body = response.json()
        return self._extract_groq_text(body)

    def _call_ollama(self, prompt: str, model: str) -> str:
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a factual assistant. If unsure, reply 'I do not know'. Do not hallucinate."},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": 1024,
            "temperature": 0.0,
        }
        response = requests.post(OLLAMA_URL, json=payload, timeout=30)
        response.raise_for_status()
        body = response.json()
        return self._extract_ollama_text(body)

    def _extract_ollama_text(self, body: dict) -> str:
        if "choices" in body and body["choices"]:
            first = body["choices"][0]
            if isinstance(first, dict) and "message" in first:
                content = first["message"].get("content", "")
                if isinstance(content, str):
                    return content.strip()
                return json.dumps(content, indent=2)
        return json.dumps(body, indent=2)

    def _extract_groq_text(self, body: dict) -> str:
        # Prefer structured 'output' entries (may include reasoning_text + message parts)
        if "output" in body and body["output"]:
            chunks = []
            for entry in body["output"]:
                if not isinstance(entry, dict):
                    continue
                if entry.get("type") == "reasoning_text" and entry.get("text"):
                    continue  # skip reasoning, keep only the final answer
                content = entry.get("content")
                if content is None:
                    content = entry.get("text")
                if isinstance(content, str):
                    chunks.append(content.strip())
                elif isinstance(content, list):
                    for part in content:
                        if isinstance(part, dict):
                            text = part.get("text")
                            if text:
                                chunks.append(str(text).strip())
            if chunks:
                return self._clean_answer("\n".join(c for c in chunks if c))
        if "choices" in body and body["choices"]:
            first = body["choices"][0]
            if isinstance(first, dict) and "message" in first:
                content = first["message"].get("content", "")
                if isinstance(content, str):
                    return self._clean_answer(content.strip())
                return json.dumps(content, indent=2)
        return json.dumps(body, indent=2)

    def _clean_answer(self, text: str) -> str:
        """Drop chain-of-thought prose and keep only the test-case Markdown."""
        # 1. If the model wrapped everything in a fenced block, unwrap it.
        fenced = re.search(r"```(?:markdown)?\s*(.*?)```", text, re.DOTALL)
        if fenced:
            text = fenced.group(1).strip()

        # 2. Cut trailing reasoning: reasoning usually starts with "But", "However",
        #    "We need", "Let's output", "Note:", etc. after the first test case set.
        #    Match only standalone line starts (not table rows / mid-sentence).
        for marker in ("\nBut ", "\nHowever", "\nWe ", "\nI ", "\nNote:", "\nWait,", "\nLet"):
            idx = text.find(marker)
            if idx != -1:
                # Only cut if the marker appears after at least one test case block.
                first_case = text.find("## TC-")
                if first_case != -1 and idx > first_case:
                    text = text[:idx].strip()
                    break

        # 3. If the model put reasoning before the answer, start at the first "## TC-".
        idx = text.find("## TC-")
        if idx != -1:
            return text[idx:].strip()

        # 4. Fall back to any test-case marker.
        for marker in ("**Test Case", "Test Case", "TC-", "### "):
            idx = text.find(marker)
            if idx != -1:
                return text[idx:].strip()
        return text.strip()
