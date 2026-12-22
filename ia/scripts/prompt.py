# SPDX-License-Identifier: GPL-3.0-or-later
"""The messages a model reads for one case of the suite.

The system prompt is ia/prompts/system-v0.txt. The user message carries the
request first, then the steps already taken with what changed after each one,
and the screen as it is now: what stays the same from one step to the next
goes first, so a server that keeps its prompt cache reuses it.
"""

import json
from pathlib import Path

PROMPTS = Path(__file__).resolve().parents[1] / "prompts"
SYSTEM_VERSION = "v0"


def system_prompt(version=SYSTEM_VERSION):
    return (PROMPTS / ("system-%s.txt" % version)).read_text(encoding="utf-8")


def user_message(case):
    parts = ["Request: %s" % case["request"]]
    history = case.get("history") or []
    if history:
        steps = ["Done so far:"]
        for number, step in enumerate(history, 1):
            steps.append("%d. %s" % (number, json.dumps(step["action"], ensure_ascii=False, sort_keys=True)))
            if step.get("changes"):
                steps.append("Changes:\n%s" % step["changes"])
        parts.append("\n".join(steps))
    parts.append("Screen now:\n%s" % case["screen"].rstrip("\n"))
    return "\n\n".join(parts)


def messages(case, version=SYSTEM_VERSION):
    """Chat messages, as OpenAI-compatible servers (llama.cpp, Ollama) and the
    chat templates of most models take them."""
    return [
        {"role": "system", "content": system_prompt(version)},
        {"role": "user", "content": user_message(case)},
    ]
