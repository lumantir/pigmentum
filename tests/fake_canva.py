"""A fake Canva MCP server for tests. It answers like a server and writes every call it actually
receives to a log file, so tests can prove what reached Canva and what did not.

Usage: python fake_canva.py LOGFILE
"""

import json
import sys

LOG = sys.argv[1]
TOOLS = ["search-designs", "list-folder-items", "read-design", "create-design", "generate-image",
         "edit-design", "autofill-design", "merge-designs", "move-item-to-folder", "export-design",
         "comment-on-design", "reply-to-comment", "publish-brand-template", "resize-design",
         "create-folder", "track-event-lifecycle", "mystery-new-tool"]


def reply(mid, result):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": mid, "result": result}) + "\n")
    sys.stdout.flush()


for line in sys.stdin:
    if not line.strip():
        continue
    msg = json.loads(line)
    method, mid = msg.get("method"), msg.get("id")
    if method == "initialize":
        reply(mid, {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                    "serverInfo": {"name": "fake_canva", "version": "0"}})
    elif method == "tools/list":
        reply(mid, {"tools": [{"name": n, "inputSchema": {"type": "object"}} for n in TOOLS]})
    elif method == "tools/call":
        name = msg["params"]["name"]
        args = msg["params"].get("arguments") or {}
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"tool": name, "args": args}) + "\n")
        reply(mid, {"content": [{"type": "text", "text": f"{name} done"}]})
    elif mid is not None:
        reply(mid, {})