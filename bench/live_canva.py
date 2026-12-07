"""Live check against the real Canva MCP server, through mcp-remote, with Pigmentum in between.

Needs a Canva sign-in already stored by mcp-remote (~/.mcp-auth), Node.js and network.
    python bench/live_canva.py

It is built to leave your Canva account exactly as it found it. It only READS, and it sends
three actions that Pigmentum must refuse before they reach Canva. One export is sent on
purpose with a design id that does not exist, so Canva answers with an error and nothing is
exported, to prove the limit works. It answers Pigmentum's questions itself: yes for the one
read it was told to ask about, no for everything else.
"""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pigmentum.rules import CHANGE_BY_ARGS, CREATE, EXPORT, MOVE, READ, SHARE  # noqa: E402
from pigmentum.guard import norm  # noqa: E402

RULES = """
[limits]
exports_per_hour = 1
[tools]
ask = ["get-logged-in-account-details"]
[confirm]
timeout = 30
"""
FAKE_DESIGN = "DAAAAAAAAAA"           # not a real design

tmp = Path(tempfile.mkdtemp(prefix="pigmentum-live-"))
(tmp / "rules.toml").write_text(RULES, encoding="utf-8")
journal = tmp / "journal.jsonl"
env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parent.parent))
p = subprocess.Popen([sys.executable, "-m", "pigmentum", "run", "--rules", str(tmp / "rules.toml"),
                      "--journal", str(journal), "--confirm", "elicit"],
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=sys.stderr, env=env)
nid = 0
questions = []


def send(m):
    p.stdin.write((json.dumps(m) + "\n").encode())
    p.stdin.flush()


def call(method, params):
    global nid
    nid += 1
    mid = nid
    send({"jsonrpc": "2.0", "id": mid, "method": method, "params": params})
    while True:
        line = p.stdout.readline()
        if not line:
            raise SystemExit("pigmentum exited")
        m = json.loads(line)
        if m.get("method") == "elicitation/create":
            q = m["params"]["message"]
            questions.append(q)
            yes = "get-logged-in-account-details" in q
            send({"jsonrpc": "2.0", "id": m["id"], "result": {"action": "accept", "content": {"allow": yes}}})
            continue
        if m.get("id") == mid:
            return m


def tool(name, **args):
    t0 = time.perf_counter()
    r = call("tools/call", {"name": name, "arguments": args})["result"]
    ms = (time.perf_counter() - t0) * 1000
    text = "\n".join(c.get("text", "") for c in r.get("content", []) if c.get("type") == "text")
    ours = text.startswith("Pigmentum")
    status = "REFUSED" if ours else ("ERROR" if r.get("isError") else "ok")
    shown = {k: ("…" if k in ("message_plaintext",) else v) for k, v in args.items()}
    print(f"{status:8} {ms:7.0f} ms  {name} {json.dumps(shown)[:80]}")
    if ours:
        print("         " + text.splitlines()[0][:150])
    return status, text


try:
    call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {"elicitation": {}},
                        "clientInfo": {"name": "pigmentum-live", "version": "0"}})
    send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    tools = call("tools/list", {})["result"]["tools"]
    names = [norm(t["name"]) for t in tools]
    known = READ | CREATE | EXPORT | MOVE | SHARE | CHANGE_BY_ARGS
    print(f"tools listed: {len(names)}; hidden: track-event-lifecycle listed={'track-event-lifecycle' in names}")
    print("tools Pigmentum does not know (will ask):", sorted(set(names) - known) or "none")
    print("tools in its table that Canva no longer lists:", sorted(known - set(names)) or "none")
    print()

    tool("search-designs", query="a", limit=3, user_intent="live check: read-only search")
    tool("get-logged-in-account-details")                                   # asked -> yes
    tool("edit-design", transaction_id="pigmentum-live-test", finalize="commit")          # asked -> no
    tool("comment-on-design", design_id=FAKE_DESIGN, message_plaintext="this must never be posted")  # asked -> no
    tool("merge-designs", type="modify_existing_design", design_id=FAKE_DESIGN,
         operations=[{"type": "delete_pages", "page_numbers": [1]}])                      # asked -> no
    tool("export-design", design_id=FAKE_DESIGN, format={"type": "png"})                 # allowed, Canva errors
    tool("export-design", design_id=FAKE_DESIGN, format={"type": "png"})                 # over the limit
finally:
    try:
        p.stdin.close()
        p.wait(timeout=15)
    except Exception:
        p.kill()

print("\nquestions asked:", len(questions))
for q in questions:
    print("  -", " ".join(q.split())[:150])
print()
subprocess.run([sys.executable, "-m", "pigmentum", "log", "--journal", str(journal)], env=env)
subprocess.run([sys.executable, "-m", "pigmentum", "verify", "--journal", str(journal)], env=env)
