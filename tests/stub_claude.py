#!/usr/bin/env python3
"""Fake `claude` for tests. Behaviour comes from the STUB_MODE environment variable."""
import os
import sys
import time

mode = os.environ.get("STUB_MODE", "ok")
prompt = sys.stdin.read() if "--version" not in sys.argv else ""
log = os.environ.get("STUB_LOG")
if log:
    with open(log, "a") as f:
        f.write(" ".join(sys.argv[1:]) + "\n" + prompt + "\n=====END=====\n")
if "--version" in sys.argv:
    print("9.9.9 (Claude Code)")
elif mode == "ok":
    if "Send exactly ONE email" in prompt:
        print("SENT msg-123")
    else:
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
elif mode == "notool":
    if "Send exactly ONE email" in prompt:
        print("I don't have access to that tool.\nERROR tool not available")
    else:
        print("# KM Radar -- today\n\n### Thing -- WATCH\nhttps://example.com/v2")
