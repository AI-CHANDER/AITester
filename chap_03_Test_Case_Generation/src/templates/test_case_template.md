Create detailed QA test cases for the following Jira ticket.

Ticket Key: {{issue_key}}
Summary: {{summary}}
Description:
{{description}}

Acceptance Criteria:
{{acceptance_criteria}}

Instructions — follow these EXACTLY:
- Generate test cases covering positive, negative, and edge-case scenarios derived strictly from the ticket above.
- Output ONLY the test cases. Do NOT include any analysis, reasoning, explanation, or commentary.
- Do NOT output JSON, code fences, or any wrapper text.
- Start your answer directly with the first test case heading.
- Format each test case as a Markdown section. Use this EXACT structure (only replace the placeholder values):

```markdown
## TC-1 — Verify login with valid credentials

| Field | Value |
|---|---|
| Priority | High |
| Preconditions | User is registered. |
| Test Steps | 1. Open the login page.<br>2. Enter valid credentials.<br>3. Click Login. |
| Expected Result | User is redirected to the dashboard. |
| Notes | — |
```

- Number test cases sequentially (TC-1, TC-2, ...).
- Every test case must have: Priority, Preconditions, Test Steps, Expected Result, Notes.
- If the ticket does not specify something, write "Not specified" instead of guessing.
