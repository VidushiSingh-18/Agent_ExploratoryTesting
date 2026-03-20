# jira_tools.py
# Jira REST API v3 — create bugs, attach screenshots, log locally.

import os
import base64
import requests
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

JIRA_BASE_URL    = os.getenv("JIRA_BASE_URL", "").rstrip("/")
JIRA_EMAIL       = os.getenv("JIRA_EMAIL", "")
JIRA_API_TOKEN   = os.getenv("JIRA_API_TOKEN", "")
JIRA_PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY", "QA")

_creds = base64.b64encode(f"{JIRA_EMAIL}:{JIRA_API_TOKEN}".encode()).decode()
HEADERS = {
    "Authorization": f"Basic {_creds}",
    "Content-Type":  "application/json",
    "Accept":        "application/json",
}


def _configured() -> bool:
    return all([JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN, JIRA_PROJECT_KEY])


def _priority(severity: str) -> str:
    return {"high": "High", "medium": "Medium", "low": "Low"}.get(
        severity.lower(), "Medium"
    )


def _adf_para(label: str, value: str) -> dict:
    return {
        "type": "paragraph",
        "content": [
            {"type": "text", "text": f"{label}: ", "marks": [{"type": "strong"}]},
            {"type": "text", "text": value},
        ],
    }


def create_jira_bug(
    summary: str,
    area: str,
    severity: str,
    steps_to_reproduce: str,
    expected_result: str,
    actual_result: str,
    screenshot_path: str = "",
) -> str:
    """
    Create a Jira Bug ticket.
    Returns the ticket key e.g. 'QA-42' — use this in attach_screenshot_to_jira.
    Title is auto-prefixed with [AI-observation].
    Labels: AI-observation, area-<area>, exploratory-testing.
    """
    if not _configured():
        return "Jira not configured — check .env (JIRA_BASE_URL, EMAIL, TOKEN, PROJECT_KEY)"

    description = {
        "type": "doc",
        "version": 1,
        "content": [
            {"type": "heading", "attrs": {"level": 3},
             "content": [{"type": "text", "text": "Bug Overview"}]},
            _adf_para("Feature Area",  area),
            _adf_para("Severity",      severity),
            _adf_para("Detected by",   "AI Exploratory Agent (GPT-4o + Playwright)"),
            _adf_para("Date",          datetime.now().strftime("%Y-%m-%d %H:%M")),

            {"type": "heading", "attrs": {"level": 3},
             "content": [{"type": "text", "text": "Steps to Reproduce"}]},
            {"type": "paragraph",
             "content": [{"type": "text", "text": steps_to_reproduce}]},

            {"type": "heading", "attrs": {"level": 3},
             "content": [{"type": "text", "text": "Expected Result"}]},
            {"type": "paragraph",
             "content": [{"type": "text", "text": expected_result}]},

            {"type": "heading", "attrs": {"level": 3},
             "content": [{"type": "text", "text": "Actual Result"}]},
            {"type": "paragraph",
             "content": [{"type": "text", "text": actual_result}]},

            {"type": "paragraph",
             "content": [{"type": "text",
                          "text": f"Screenshot: {screenshot_path or 'see attachment'}",
                          "marks": [{"type": "em"}]}]},
        ],
    }

    payload = {
        "fields": {
            "project":     {"key": JIRA_PROJECT_KEY},
            "summary":     f"[AI-observation] {summary}",
            "description": description,
            "issuetype":   {"name": "Bug"},
            "priority":    {"name": _priority(severity)},
            "labels":      ["AI-observation", f"area-{area.lower()}", "exploratory-testing"],
        }
    }

    try:
        r = requests.post(
            f"{JIRA_BASE_URL}/rest/api/3/issue",
            json=payload, headers=HEADERS, timeout=15
        )
        r.raise_for_status()
        key = r.json().get("key", "unknown")
        return f"Jira ticket created: {key} | {JIRA_BASE_URL}/browse/{key}"
    except requests.exceptions.HTTPError as e:
        return f"Jira error {e.response.status_code}: {e.response.text[:200]}"
    except Exception as e:
        return f"Jira request failed: {e}"


def attach_screenshot_to_jira(ticket_key: str, screenshot_path: str) -> str:
    """Attach a local screenshot PNG to an existing Jira ticket."""
    if not _configured():
        return "Jira not configured"
    if not os.path.exists(screenshot_path):
        return f"File not found: {screenshot_path}"

    try:
        with open(screenshot_path, "rb") as f:
            r = requests.post(
                f"{JIRA_BASE_URL}/rest/api/3/issue/{ticket_key}/attachments",
                headers={"Authorization": f"Basic {_creds}", "X-Atlassian-Token": "no-check"},
                files={"file": (os.path.basename(screenshot_path), f, "image/png")},
                timeout=30,
            )
            r.raise_for_status()
            return f"Screenshot attached to {ticket_key}"
    except requests.exceptions.HTTPError as e:
        return f"Attach error {e.response.status_code}: {e.response.text[:200]}"
    except Exception as e:
        return f"Attach failed: {e}"


def write_local_finding(
    area: str,
    severity: str,
    summary: str,
    steps: str,
    expected: str,
    actual: str,
    jira_ticket: str = "",
    screenshot_path: str = "",
) -> str:
    """Always write to local findings.txt — backup even when Jira is down."""
    os.makedirs("reports", exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = (
        f"\n{'─'*60}\n"
        f"[FINDING]  {ts}\n"
        f"Area        : {area}\n"
        f"Severity    : {severity}\n"
        f"Summary     : {summary}\n"
        f"Jira Ticket : {jira_ticket or 'not logged'}\n"
        f"Screenshot  : {screenshot_path or 'none'}\n"
        f"\nSteps:\n{steps}\n"
        f"\nExpected : {expected}\n"
        f"Actual   : {actual}\n"
    )
    with open("reports/findings.txt", "a", encoding="utf-8") as f:
        f.write(entry)
    return f"Local finding saved: [{severity}] {summary[:60]}"


def write_local_pass(area: str, flow: str, description: str) -> str:
    """Record a passing observation locally."""
    os.makedirs("reports", exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = (
        f"\n{'─'*60}\n"
        f"[PASS]  {ts}\n"
        f"Area        : {area}\n"
        f"Flow        : {flow}\n"
        f"Description : {description}\n"
    )
    with open("reports/findings.txt", "a", encoding="utf-8") as f:
        f.write(entry)
    return f"Pass saved: {flow} — {description[:60]}"