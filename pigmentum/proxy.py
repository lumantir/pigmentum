"""The proxy: sits between an MCP client (Claude, Cursor, Codex, DeepSeek Harness...) and
Canva's MCP server, over standard input and output. It changes neither of them.

Every tools/call is checked by the guard before it reaches Canva. Reading and creating go
through; saving over a design, deleting pages, commenting and publishing wait for a person.
"""

from __future__ import annotations

import itertools
import json
import os
import shutil
import subprocess
import sys
import threading

from . import ask
from .guard import Decision, Guard
from .journal import Journal
from .rules import SERVER_URL, Rules


def default_server() -> list[str]:
    npx = shutil.which("npx") or "npx"
    return [npx, "-y", "mcp-remote@latest", SERVER_URL]


class Proxy:
    def __init__(self, rules: Rules, server_cmd: list[str], journal: Journal,
                 confirm: str = "auto", log=None):
        self.rules = rules
        self.guard = Guard(rules)
        self.server_cmd = server_cmd
        self.journal = journal
        self.confirm_mode = confirm
        self.log = log or (lambda msg: print(f"[pigmentum] {msg}", file=sys.stderr, flush=True))

        self.client_can_elicit = False
        self._ids = itertools.count(1)
        self._waiters: dict[str, tuple[threading.Event, dict]] = {}
        self._list_ids: set[str] = set()
        self._out_lock = threading.Lock()
        self._in_lock = threading.Lock()
        self._ask_lock = threading.Lock()        # one question on screen at a time
        self.child: subprocess.Popen | None = None
        self._client_out = sys.stdout.buffer
        self._client_in = sys.stdin.buffer

    # ---- plumbing -----------------------------------------------------------------------
    def _write(self, stream, lock, msg) -> None:
        data = msg if isinstance(msg, (bytes, str)) else json.dumps(msg, ensure_ascii=False)
        if isinstance(data, str):
            data = data.encode("utf-8")
        with lock:
            stream.write(data.rstrip(b"\r\n") + b"\n")
            stream.flush()

    def _to_client(self, msg) -> None:
        self._write(self._client_out, self._out_lock, msg)

    def _to_server(self, msg) -> None:
        assert self.child and self.child.stdin
        self._write(self.child.stdin, self._in_lock, msg)

    def _request_client(self, method: str, params: dict, timeout: float) -> dict | None:
        rid = f"pigmentum-{next(self._ids)}"
        ev, box = threading.Event(), {}
        self._waiters[rid] = (ev, box)
        try:
            self._to_client({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
            return box.get("msg") if ev.wait(timeout) else None
        finally:
            self._waiters.pop(rid, None)

    def _resolve(self, msg: dict) -> bool:
        rid = msg.get("id")
        if isinstance(rid, str) and rid in self._waiters and "method" not in msg:
            ev, box = self._waiters[rid]
            box["msg"] = msg
            ev.set()
            return True
        return False

    # ---- main loop ----------------------------------------------------------------------
    def run(self) -> int:
        env = dict(os.environ)
        self.child = subprocess.Popen(self.server_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=None, env=env)
        threading.Thread(target=self._server_loop, daemon=True).start()
        self.log(f"guarding {' '.join(self.server_cmd)} with {self.rules.source}; journal {self.journal.path}")
        try:
            for raw in self._client_in:
                if raw.strip():
                    self._from_client(raw)
        finally:
            try:
                self.child.stdin.close()
            except Exception:
                pass
            try:
                self.child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.child.kill()
        return self.child.returncode or 0

    def _from_client(self, raw: bytes) -> None:
        try:
            msg = json.loads(raw)
        except json.JSONDecodeError:
            self._to_server(raw)
            return
        if not isinstance(msg, dict):
            self._to_server(raw)
            return
        if self._resolve(msg):
            return
        method = msg.get("method")
        if method == "initialize":
            caps = (msg.get("params") or {}).get("capabilities") or {}
            self.client_can_elicit = "elicitation" in caps
        if method == "tools/list" and "id" in msg:
            self._list_ids.add(json.dumps(msg["id"]))
        if method == "tools/call" and "id" in msg:
            threading.Thread(target=self._handle_call, args=(msg,), daemon=True).start()
            return
        self._to_server(raw)

    def _server_loop(self) -> None:
        assert self.child and self.child.stdout
        for raw in self.child.stdout:
            if not raw.strip():
                continue
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                self._to_client(raw)
                continue
            if isinstance(msg, dict) and "id" in msg and "method" not in msg:
                key = json.dumps(msg["id"])
                if key in self._list_ids:
                    self._list_ids.discard(key)
                    msg = self._filter_tools(msg)
                    self._to_client(msg)
                    continue
            self._to_client(raw)
        self.log("Canva server connection ended")
        os._exit(self.child.wait() if self.child else 0)

    def _filter_tools(self, msg: dict) -> dict:
        tools = ((msg.get("result") or {}).get("tools")) or []
        if self.rules.deny and tools:
            from .guard import norm
            msg["result"]["tools"] = [t for t in tools if norm(t.get("name", "")) not in self.rules.deny]
        return msg

    # ---- a tool call ---------------------------------------------------------------------
    def _handle_call(self, msg: dict) -> None:
        params = msg.get("params") or {}
        tool = str(params.get("name", ""))
        args = params.get("arguments") or {}
        how = ""
        try:
            decision = self.guard.decide(tool, args)
            outcome = decision.action
            if decision.action == "ask":
                ok, how = self._confirm(decision)
                outcome = "approved" if ok else "declined"
                if ok:
                    over = self.guard.over_limit(decision.counts)   # a limit may have closed while asking
                    if over:
                        decision, outcome = over, "deny"
        except Exception as exc:  # the guard failing must never let a call through
            decision, outcome = Decision("deny", f"Pigmentum error: {exc}"), "deny"
        self.journal.write(tool=tool, args=args, decision=outcome, reason=decision.reason or None,
                           asked=decision.labels or None, how=how or None)
        if outcome in ("allow", "approved"):
            self.guard.sent(decision)
            self._to_server(msg)
            return
        if outcome == "declined":
            text = ("Pigmentum: a person declined this Canva action, or did not answer in time. "
                    "Do not try another way to do the same thing; ask the user what they want instead.")
        else:
            text = (f"Pigmentum refused this Canva action: {decision.reason}. "
                    "This is a rule set by the user, outside the model. Do not try to work around it; "
                    "tell the user what you wanted to do and why.")
        self.log(f"{outcome}: {tool} ({decision.reason or how})")
        self._to_client({"jsonrpc": "2.0", "id": msg["id"],
                         "result": {"content": [{"type": "text", "text": text}], "isError": True}})

    # ---- asking a person -----------------------------------------------------------------
    def _confirm(self, decision: Decision) -> tuple[bool, str]:
        question = "\n".join(f"• {q}" for q in decision.questions)
        mode = self.confirm_mode
        with self._ask_lock:
            if mode == "deny":
                return False, "confirm=deny"
            if mode in ("auto", "elicit") and self.client_can_elicit:
                reply = self._request_client("elicitation/create", {
                    "message": f"Pigmentum: an AI agent wants to\n{question}\n\nAllow this once?",
                    "requestedSchema": {"type": "object",
                                        "properties": {"allow": {"type": "boolean", "title": "Allow this once",
                                                                 "default": False}},
                                        "required": ["allow"]},
                }, self.rules.timeout)
                if reply and "result" in reply:
                    res = reply["result"] or {}
                    content = res.get("content")
                    ok = res.get("action") == "accept" and (content is None or bool(content.get("allow")))
                    return ok, "client: " + ("allowed" if ok else str(res.get("action", "declined")))
                if reply is None:
                    return False, "client: no answer"
                if mode == "elicit":
                    return False, "client could not ask"
            if mode in ("auto", "dialog") and ask.dialog_available():
                return ask.ask_dialog(question, self.rules.timeout)
            return False, "no way to ask a person"
