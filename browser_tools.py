# browser_tools.py
# All Playwright browser actions the agent can call.
# Each function returns a plain string — that result goes back to GPT-4o.

import os
from datetime import datetime
from playwright.sync_api import Page


def navigate(page: Page, url: str) -> str:
    page.goto(url, wait_until="domcontentloaded", timeout=20000)
    return f"Navigated to: {url} | Title: {page.title()}"


def go_back(page: Page) -> str:
    page.go_back(wait_until="domcontentloaded", timeout=10000)
    return f"Went back. Now at: {page.url}"


def reload(page: Page) -> str:
    page.reload(wait_until="domcontentloaded", timeout=10000)
    return f"Reloaded. Now at: {page.url}"


def get_page_info(page: Page) -> str:
    return f"URL: {page.url} | Title: {page.title()}"


def get_visible_text(page: Page) -> str:
    """Read all visible text — GPT-4o uses this to understand what's on screen."""
    text = page.evaluate("""
        () => {
            const walker = document.createTreeWalker(
                document.body, NodeFilter.SHOW_TEXT, null
            );
            const chunks = [];
            let node;
            while ((node = walker.nextNode())) {
                const t = node.textContent.trim();
                if (t.length > 1) chunks.push(t);
            }
            return chunks.slice(0, 120).join(' | ');
        }
    """)
    return f"Page text: {text}"


def get_element_text(page: Page, css_selector: str) -> str:
    try:
        text = page.locator(css_selector).first.text_content(timeout=5000)
        return f"Text of '{css_selector}': {text.strip()}"
    except Exception as e:
        return f"Element '{css_selector}' not found: {e}"


def count_elements(page: Page, css_selector: str) -> str:
    n = page.locator(css_selector).count()
    return f"Count of '{css_selector}': {n}"


def element_is_visible(page: Page, css_selector: str) -> str:
    try:
        visible = page.locator(css_selector).first.is_visible()
        return f"'{css_selector}' visible: {visible}"
    except Exception:
        return f"'{css_selector}' visible: False"


def click(page: Page, css_selector: str) -> str:
    try:
        page.locator(css_selector).first.click(timeout=8000)
        page.wait_for_load_state("domcontentloaded", timeout=8000)
        return f"Clicked '{css_selector}'. Now at: {page.url}"
    except Exception as e:
        return f"Click failed on '{css_selector}': {e}"


def fill(page: Page, css_selector: str, text: str) -> str:
    try:
        page.locator(css_selector).first.fill(text, timeout=5000)
        return f"Typed '{text}' into '{css_selector}'"
    except Exception as e:
        return f"Fill failed on '{css_selector}': {e}"


def press_key(page: Page, css_selector: str, key: str) -> str:
    try:
        page.locator(css_selector).first.press(key, timeout=5000)
        return f"Pressed '{key}' on '{css_selector}'"
    except Exception as e:
        return f"Key press failed: {e}"


def clear_field(page: Page, css_selector: str) -> str:
    try:
        page.locator(css_selector).first.fill("")
        return f"Cleared '{css_selector}'"
    except Exception as e:
        return f"Clear failed: {e}"


def hover(page: Page, css_selector: str) -> str:
    try:
        page.locator(css_selector).first.hover(timeout=5000)
        return f"Hovered over '{css_selector}'"
    except Exception as e:
        return f"Hover failed: {e}"


def wait_for_element(page: Page, css_selector: str, timeout_ms: int = 8000) -> str:
    try:
        page.locator(css_selector).first.wait_for(state="visible", timeout=timeout_ms)
        return f"'{css_selector}' is now visible."
    except Exception as e:
        return f"'{css_selector}' did not appear: {e}"


def wait_seconds(page: Page, seconds: int) -> str:
    seconds = min(int(seconds), 10)
    page.wait_for_timeout(seconds * 1000)
    return f"Waited {seconds}s."


def take_screenshot(page: Page, filename: str) -> str:
    """
    Save a full-page screenshot to reports/screenshots/.
    Returns the saved path — pass this directly to create_jira_bug
    and attach_screenshot_to_jira.
    """
    os.makedirs("reports/screenshots", exist_ok=True)
    safe = "".join(c for c in filename if c.isalnum() or c in "-_").strip() or "shot"
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = f"reports/screenshots/{safe}_{ts}.png"
    page.screenshot(path=path, full_page=True)
    return f"Screenshot saved: {path}"