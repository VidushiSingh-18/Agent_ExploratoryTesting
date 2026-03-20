# tool_definitions.py
# JSON schema in OpenAI's function-calling format.
# GPT-4o reads this list to know what actions it can take.

TOOLS = [

    # ── BROWSER ───────────────────────────────────────────────
    {
        "type": "function",
        "function": {
            "name": "navigate",
            "description": "Open a URL in the browser.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "Full URL including https://"}
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "go_back",
            "description": "Press the browser Back button.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "reload",
            "description": "Reload the current page.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_page_info",
            "description": "Get the current page URL and title. Call after every navigation.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_visible_text",
            "description": (
                "Read all visible text on the page. "
                "Always call this after navigating so you understand what is on screen."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_element_text",
            "description": "Read the text of a specific element by CSS selector.",
            "parameters": {
                "type": "object",
                "properties": {
                    "css_selector": {"type": "string"}
                },
                "required": ["css_selector"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "count_elements",
            "description": "Count elements matching a CSS selector. Use to verify product count, cart rows etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "css_selector": {"type": "string"}
                },
                "required": ["css_selector"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "element_is_visible",
            "description": "Check if a specific element is visible on the page right now.",
            "parameters": {
                "type": "object",
                "properties": {
                    "css_selector": {"type": "string"}
                },
                "required": ["css_selector"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "click",
            "description": "Click any element — button, link, checkbox. Use CSS selectors.",
            "parameters": {
                "type": "object",
                "properties": {
                    "css_selector": {"type": "string"}
                },
                "required": ["css_selector"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "fill",
            "description": (
                "Clear a field and type text. "
                "Selectors: #username, #password, "
                ".form-control[type='search'], .input-group input"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "css_selector": {"type": "string"},
                    "text": {"type": "string"}
                },
                "required": ["css_selector", "text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "press_key",
            "description": "Press a key: Enter, Tab, Escape, ArrowDown, Backspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "css_selector": {"type": "string"},
                    "key": {"type": "string"}
                },
                "required": ["css_selector", "key"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "clear_field",
            "description": "Empty an input field without typing anything.",
            "parameters": {
                "type": "object",
                "properties": {
                    "css_selector": {"type": "string"}
                },
                "required": ["css_selector"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "hover",
            "description": "Hover over an element to reveal tooltips or menus.",
            "parameters": {
                "type": "object",
                "properties": {
                    "css_selector": {"type": "string"}
                },
                "required": ["css_selector"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "wait_for_element",
            "description": "Wait until an element becomes visible — use before interacting with dynamic content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "css_selector": {"type": "string"},
                    "timeout_ms": {"type": "integer"}
                },
                "required": ["css_selector"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "wait_seconds",
            "description": "Pause N seconds (max 10). Use sparingly.",
            "parameters": {
                "type": "object",
                "properties": {
                    "seconds": {"type": "integer"}
                },
                "required": ["seconds"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "take_screenshot",
            "description": (
                "Save a full-page screenshot to reports/screenshots/. "
                "ALWAYS call this BEFORE create_jira_bug. "
                "Use the returned path in both create_jira_bug and attach_screenshot_to_jira."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "description": "Descriptive name, no extension e.g. 'login-empty-password-bug'"
                    }
                },
                "required": ["filename"]
            }
        }
    },

    # ── JIRA ──────────────────────────────────────────────────
    {
        "type": "function",
        "function": {
            "name": "create_jira_bug",
            "description": (
                "Create a Jira Bug ticket. "
                "Auto-tagged [AI-observation]. "
                "Returns ticket key e.g. 'QA-42' — use in attach_screenshot_to_jira."
                "Always take_screenshot first."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "summary":            {"type": "string", "description": "One-line bug title"},
                    "area":               {"type": "string", "description": "Login|Search|Cart|Checkout|UI"},
                    "severity":           {"type": "string", "description": "High|Medium|Low"},
                    "steps_to_reproduce": {"type": "string", "description": "Numbered steps"},
                    "expected_result":    {"type": "string"},
                    "actual_result":      {"type": "string"},
                    "screenshot_path":    {"type": "string", "description": "Path from take_screenshot"}
                },
                "required": ["summary", "area", "severity", "steps_to_reproduce",
                             "expected_result", "actual_result"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "attach_screenshot_to_jira",
            "description": "Attach a screenshot PNG to a Jira ticket. Call right after create_jira_bug.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_key":      {"type": "string", "description": "e.g. QA-42"},
                    "screenshot_path": {"type": "string"}
                },
                "required": ["ticket_key", "screenshot_path"]
            }
        }
    },

    # ── LOCAL REPORTING ───────────────────────────────────────
    {
        "type": "function",
        "function": {
            "name": "write_local_finding",
            "description": (
                "Write finding to local reports/findings.txt. "
                "Always call alongside create_jira_bug as a backup."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "area":            {"type": "string"},
                    "severity":        {"type": "string"},
                    "summary":         {"type": "string"},
                    "steps":           {"type": "string"},
                    "expected":        {"type": "string"},
                    "actual":          {"type": "string"},
                    "jira_ticket":     {"type": "string"},
                    "screenshot_path": {"type": "string"}
                },
                "required": ["area", "severity", "summary", "steps", "expected", "actual"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_local_pass",
            "description": "Record a passing observation to local findings.txt.",
            "parameters": {
                "type": "object",
                "properties": {
                    "area":        {"type": "string"},
                    "flow":        {"type": "string"},
                    "description": {"type": "string"}
                },
                "required": ["area", "flow", "description"]
            }
        }
    }
]