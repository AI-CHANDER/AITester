import base64
import requests


class JiraClient:
    def __init__(self, base_url: str, email: str, api_token: str):
        self.base_url = base_url.strip().rstrip("/")
        self.email = email.strip()
        self.api_token = api_token.strip()
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
        })
        credentials = f"{self.email}:{self.api_token}"
        self.session.headers["Authorization"] = "Basic " + base64.b64encode(
            credentials.encode("utf-8")
        ).decode("utf-8")

    def get_issue(self, issue_key: str) -> dict:
        url = f"https://{self.base_url}/rest/api/3/issue/{issue_key}"
        response = self.session.get(url)
        response.raise_for_status()
        payload = response.json()
        fields = payload.get("fields", {})

        description = self._extract_description(fields)
        summary = fields.get("summary", "")
        acceptance_criteria = self._extract_acceptance_criteria(fields)

        return {
            "key": issue_key,
            "summary": summary,
            "description": description,
            "acceptance_criteria": acceptance_criteria,
            "raw_fields": fields,
        }

    def _extract_description(self, fields: dict) -> str:
        description = fields.get("description")
        if not description:
            return ""

        if isinstance(description, dict):
            if description.get("type") == "doc":
                content = description.get("content", [])
                return self._render_atlassian_doc(content)
            return description.get("text", "")

        return str(description)

    def _extract_acceptance_criteria(self, fields: dict) -> str:
        for field_name in ["acceptanceCriteria", "Acceptance Criteria", "customfield_10011"]:
            value = fields.get(field_name)
            if value:
                return self._render_atlassian_doc(value) if isinstance(value, dict) else str(value)
        return ""

    def _render_atlassian_doc(self, content: list) -> str:
        lines = []
        for node in content:
            node_type = node.get("type")
            if node_type == "paragraph":
                text = self._join_text(node.get("content", []))
                if text:
                    lines.append(text)
            elif node_type == "heading":
                text = self._join_text(node.get("content", []))
                if text:
                    lines.append(text)
            elif node_type == "bulletList":
                lines.extend(self._render_list(node.get("content", []), "- "))
            elif node_type == "orderedList":
                lines.extend(self._render_list(node.get("content", []), "1. "))
            elif node_type == "listItem":
                lines.append(self._join_text(node.get("content", [])))
        return "\n".join(lines).strip()

    def _render_list(self, content: list, prefix: str) -> list:
        lines = []
        for item in content:
            item_text = self._join_text(item.get("content", []))
            if item_text:
                lines.append(prefix + item_text)
        return lines

    def _join_text(self, components: list) -> str:
        texts = []
        for comp in components:
            if comp.get("type") == "text":
                texts.append(comp.get("text", ""))
            elif comp.get("type") == "hardBreak":
                texts.append("\n")
            else:
                texts.append(self._join_text(comp.get("content", [])))
        return "".join(texts)
