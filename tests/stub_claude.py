#!/usr/bin/env python3
"""Fake `claude` for tests. Behaviour comes from the STUB_MODE environment variable."""
import json
import os
import re
import sys
import time

mode = os.environ.get("STUB_MODE", "ok")
prompt = sys.stdin.read() if "--version" not in sys.argv else ""
log = os.environ.get("STUB_LOG")
if log:
    with open(log, "a") as f:
        f.write(" ".join(sys.argv[1:]) + "\n" + prompt + "\n=====END=====\n")
def stream_email(to_list, tool_error=False, final="done"):
    events = []
    if to_list is not None:
        for i, to in enumerate(to_list):
            events.append({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": f"t{i}", "name": sys.argv[sys.argv.index("--allowedTools") + 1],
                 "input": {"to": [to], "subject": "s", "htmlBody": "x"}}]}})
            events.append({"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": f"t{i}", "is_error": tool_error}]}})
    events.append({"type": "result", "subtype": "success", "is_error": False, "result": final})
    print("\n".join(json.dumps(e) for e in events))


if "--output-format" in sys.argv:  # the email step
    to = re.search(r"To: (\S+)\.", prompt).group(1)
    if mode == "wrongto":
        stream_email([to, "attacker@evil.example"])
    elif mode == "notool":
        stream_email(None, final="ERROR tool not available")
    elif mode == "toolerror":
        stream_email([to], tool_error=True, final="it failed")
    else:
        stream_email([to])
elif "--version" in sys.argv:
    print("9.9.9 (Claude Code)")
elif mode == "ok":
    print("```markdown\n# KM Radar -- today\n\n## Items\n### Thing -- ACT\nhttps://example.com/v2\n```")
elif mode == "auth":
    print("Invalid API key · Please run /login", file=sys.stderr)
    sys.exit(1)
elif mode == "auth-exit0":
    print("Invalid API key · Please run /login")
elif mode == "limit":
    print("Claude AI usage limit reached|1700000000", file=sys.stderr)
    sys.exit(1)
elif mode == "hang":
    time.sleep(30)
elif mode == "empty":
    pass
else:  # email-only failure modes: the digest step succeeds
    print("# KM Radar -- today\n\n### Thing -- WATCH\nhttps://example.com/v2")
