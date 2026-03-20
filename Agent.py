# agent.py
# ─────────────────────────────────────────────────────────────────
# PURE EXPLORATORY TEST AGENT
# OpenAI GPT-4o + Playwright + Jira
#
# There are NO scripted scenarios here.
# GPT-4o gets one open-ended goal and decides:
#   - what to test
#   - in what order
#   - which edge cases to probe
#   - when something is a bug worth filing
#
# The agent loop:
#   1. Send goal + tool menu → GPT-4o
#   2. GPT-4o replies: "call click('#signInBtn')"
#   3. agent.py dispatches → Playwright runs it
#   4. Result fed back to GPT-4o
#   5. Repeat until GPT-4o stops calling tools
#
# Run:
#   python agent.py                    → full exploratory session
#   python agent.py --depth deep       → more steps, more thorough
#   python agent.py --area login       → focus hint (LLM still decides how)
#   python agent.py --area search
#   python agent.py --area cart
#   python agent.py --area checkout
# ─────────────────────────────────────────────────────────────────

import os
import json
import argparse
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI
from playwright.sync_api import sync_playwright

from tool_definitions import TOOLS
import browser_tools as bt
import jira_tools as jt

load_dotenv(override=True)

print("===============", os.getenv("OPENAI_API_KEY", "==================="))
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SITE  = os.getenv("TARGET_URL",     "https://rahulshettyacademy.com/loginpagePractise/")
USER  = os.getenv("VALID_USERNAME", "rahulshettyacademy")
PASSW = os.getenv("VALID_PASSWORD", "Learning@830$3mK2")


# ══════════════════════════════════════════════════════════════════
# SYSTEM PROMPT
# Tells GPT-4o how to think and work — not what to test.
# The model decides what to test based on what it observes.
# ══════════════════════════════════════════════════════════════════

SYSTEM_PROMPT = f"""You are a world-class exploratory QA engineer.
You are testing a real live website using browser tools.
You have valid credentials: username={USER}  password={PASSW}

HOW YOU WORK:
- You explore freely. No test script. No predefined steps.
- After every navigation, call get_visible_text to understand the page.
- Think like a curious tester: "what would break this?", "what would a 
  real user do wrong here?", "what happens if I skip this step?"
- Test happy paths AND negative cases AND edge cases — you decide the mix.
- Cover login, search, cart, and checkout during the session.

WHEN YOU FIND A BUG:
  Step 1 → take_screenshot (filename = short description of the bug)
  Step 2 → create_jira_bug (use the screenshot path from step 1)
  Step 3 → attach_screenshot_to_jira (ticket key from step 2 + same path)
  Step 4 → write_local_finding (always — backup in case Jira is slow)

WHEN SOMETHING WORKS:
  → write_local_pass (document coverage, not just failures)

SITE SELECTORS (use these — they are reliable):
  Login page  : #username, #password, #signInBtn
  Error alert : .alert-danger
  Products    : .card  (each product card)
  Search box  : .form-control[type="search"]
  Cart link   : [routerlink="checkout"]
  Cart rows   : tbody tr
  Country     : .input-group input
  Suggestions : .suggestions li
  Buy button  : .btn-success

You may discover other selectors by reading get_visible_text output.
If a selector fails, try a different one — don't stop.
"""


# ══════════════════════════════════════════════════════════════════
# OPEN-ENDED EXPLORATION GOALS
# These are NOT scenarios — they are broad goals with zero scripting.
# GPT-4o decides every single action from here.
# ══════════════════════════════════════════════════════════════════

GOALS = {

    # ── Default: full site, GPT-4o decides everything ─────────
    "full": f"""
Perform a thorough exploratory test session on: {SITE}

You have full freedom to explore. Cover these areas in any order you choose:
- Login (valid flow + at least 3 negative/edge cases you pick)
- Product search (try inputs you think might reveal bugs)
- Cart (add products, verify state, probe edge cases)
- Checkout (complete a purchase + probe validation gaps)

There is no script. Use your QA instincts.
Explore for at least 5 distinct E2E scenarios before concluding.
Log every bug to Jira with screenshot. Log every pass locally.
""",

    # ── Area hints — still no scripting, just a focus ─────────
    "login": f"""
Perform deep exploratory testing of the LOGIN feature on: {SITE}
You decide what to test. Explore broadly and creatively.
Think about: validation, security, UX, session behaviour, edge inputs.
Cover at least 6 different login scenarios of your own choosing.
Log every finding to Jira with screenshot.
""",

    "search": f"""
Login to {SITE} (credentials available in your context), then
perform deep exploratory testing of the SEARCH feature.
You decide what to test. Think about: accuracy, edge inputs,
case sensitivity, special characters, state persistence.
Log every finding to Jira with screenshot.
""",

    "cart": f"""
Login to {SITE}, then perform deep exploratory testing of the CART.
You decide what to test. Think about: count accuracy, state after
navigation, deletion behaviour, empty cart, duplicate products.
Log every finding to Jira with screenshot.
""",

    "checkout": f"""
Login to {SITE}, add a product to cart, then perform deep
exploratory testing of the CHECKOUT flow.
You decide what to test. Think about: required field validation,
country autocomplete, terms checkbox, confirmation state,
back-navigation after purchase.
Log every finding to Jira with screenshot.
""",
}

DEPTH_STEPS = {
    "quick": 50,   # ~5-10 min
    "normal": 80,  # ~15-20 min (default)
    "deep": 120,   # ~30-40 min
}


# ══════════════════════════════════════════════════════════════════
# TOOL DISPATCHER
# GPT-4o says "call click({'css_selector': '#signInBtn'})"
# This maps that name to the actual Python function.
# ══════════════════════════════════════════════════════════════════

def dispatch(name: str, args: dict, page) -> str:
    browser_map = {
        "navigate":           lambda: bt.navigate(page, **args),
        "go_back":            lambda: bt.go_back(page),
        "reload":             lambda: bt.reload(page),
        "get_page_info":      lambda: bt.get_page_info(page),
        "get_visible_text":   lambda: bt.get_visible_text(page),
        "get_element_text":   lambda: bt.get_element_text(page, **args),
        "count_elements":     lambda: bt.count_elements(page, **args),
        "element_is_visible": lambda: bt.element_is_visible(page, **args),
        "click":              lambda: bt.click(page, **args),
        "fill":               lambda: bt.fill(page, **args),
        "press_key":          lambda: bt.press_key(page, **args),
        "clear_field":        lambda: bt.clear_field(page, **args),
        "hover":              lambda: bt.hover(page, **args),
        "wait_for_element":   lambda: bt.wait_for_element(page, **args),
        "wait_seconds":       lambda: bt.wait_seconds(page, **args),
        "take_screenshot":    lambda: bt.take_screenshot(page, **args),
    }
    jira_map = {
        "create_jira_bug":           lambda: jt.create_jira_bug(**args),
        "attach_screenshot_to_jira": lambda: jt.attach_screenshot_to_jira(**args),
        "write_local_finding":       lambda: jt.write_local_finding(**args),
        "write_local_pass":          lambda: jt.write_local_pass(**args),
    }

    if name in browser_map:
        return browser_map[name]()
    if name in jira_map:
        return jira_map[name]()
    return f"Unknown tool: {name}"


# ══════════════════════════════════════════════════════════════════
# THE AGENT LOOP
# ══════════════════════════════════════════════════════════════════

def run(goal: str, max_steps: int):

    print("\n" + "═" * 64)
    print("  OpenAI Exploratory QA Agent")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  |  gpt-4o  |  max {max_steps} steps")
    print("═" * 64)
    print(f"\nGoal (open-ended — GPT-4o decides everything):\n{goal.strip()}\n")

    # Session header in local findings file
    os.makedirs("reports", exist_ok=True)
    with open("reports/findings.txt", "a", encoding="utf-8") as f:
        f.write(
            f"\n{'═'*64}\n"
            f"  SESSION: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"  Model  : gpt-4o\n"
            f"  Site   : {SITE}\n"
            f"{'═'*64}\n"
        )

    # Conversation history — grows with every step
    # GPT-4o sees the full history so it remembers what it already tested
    messages = [
        {"role": "system",  "content": SYSTEM_PROMPT},
        {"role": "user",    "content": goal},
    ]

    step = bugs = passes = 0
    jira_tickets = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=False, slow_mo=350)
        ctx     = browser.new_context(viewport={"width": 1280, "height": 800})
        page    = ctx.new_page()

        try:
            while step < max_steps:
                step += 1
                print(f"\n[Step {step:02d}] Asking GPT-4o...")

                # ── Call OpenAI ────────────────────────────────
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages,
                    tools=TOOLS,
                    tool_choice="auto",
                    temperature=0.3,
                    max_tokens=1024,
                )

                msg = response.choices[0].message

                # Add assistant turn to history
                assistant_entry = {"role": "assistant", "content": msg.content or ""}
                if msg.tool_calls:
                    assistant_entry["tool_calls"] = [
                        {
                            "id":   tc.id,
                            "type": "function",
                            "function": {
                                "name":      tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in msg.tool_calls
                    ]
                messages.append(assistant_entry)

                # ── No tool calls = GPT-4o is done ────────────
                if not msg.tool_calls:
                    print("\n[Agent] GPT-4o finished — no more tool calls.")
                    if msg.content:
                        print(f"\n[GPT-4o summary]\n{msg.content}\n")
                    break

                # ── Execute tools GPT-4o requested ────────────
                for tc in msg.tool_calls:
                    name = tc.function.name
                    args = json.loads(tc.function.arguments)

                    # Print what GPT-4o decided
                    preview = ", ".join(
                        f"{k}={repr(str(v))[:45]}" for k, v in args.items()
                    )
                    print(f"  → {name}({preview})")

                    if name == "create_jira_bug":    bugs    += 1
                    if name == "write_local_pass":   passes  += 1

                    try:
                        result = dispatch(name, args, page)
                    except Exception as e:
                        result = f"ERROR: {e}"

                    print(f"     ↳ {str(result)[:110]}")

                    # Track Jira ticket keys created
                    if name == "create_jira_bug" and "created:" in result.lower():
                        key = result.split("created:")[-1].strip().split()[0]
                        jira_tickets.append(key)

                    # Feed result back into conversation
                    messages.append({
                        "role":         "tool",
                        "tool_call_id": tc.id,
                        "content":      str(result),
                    })

        except KeyboardInterrupt:
            print("\n[Agent] Stopped by user.")
        finally:
            browser.close()

    # ── Session summary ────────────────────────────────────────
    summary = (
        f"\n{'─'*64}\n"
        f"  Session ended : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"  Steps taken   : {step}\n"
        f"  Bugs filed    : {bugs}\n"
        f"  Passes logged : {passes}\n"
        f"  Jira tickets  : {', '.join(jira_tickets) if jira_tickets else 'none'}\n"
        f"  Report        : reports/findings.txt\n"
        f"  Screenshots   : reports/screenshots/\n"
        f"{'─'*64}\n"
    )
    print(summary)
    with open("reports/findings.txt", "a", encoding="utf-8") as f:
        f.write(summary)


# ══════════════════════════════════════════════════════════════════
# ENTRY POINT
# ══════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="OpenAI Exploratory QA Agent — GPT-4o decides everything"
    )
    parser.add_argument(
        "--area",
        choices=list(GOALS.keys()),
        default="full",
        help=(
            "Area focus hint (default: full). "
            "GPT-4o still decides HOW to test — this is just a focus nudge."
        ),
    )
    parser.add_argument(
        "--depth",
        choices=list(DEPTH_STEPS.keys()),
        default="normal",
        help="quick=50 steps (~5min)  normal=80 (~15min)  deep=120 (~30min)",
    )

    args      = parser.parse_args()
    max_steps = DEPTH_STEPS[args.depth]
    goal      = GOALS[args.area]

    run(goal=goal, max_steps=20)