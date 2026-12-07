"""End to end: a client talks to the real Pigmentum process, which talks to a fake Canva server.
The fake server logs every call it receives, so we check what actually got through."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

RULES = """
[limits]
exports_per_hour = 2
[confirm]
timeout = 5
"""


class Session:
    def __init__(self, tmp: Path, confirm="deny", elicit_answer=None, rules=RULES):
        self.log = tmp / "canva.log"
        self.journal = tmp / "journal.jsonl"
        rules_file = tmp / "rules.toml"
        rules_file.write_text(rules, encoding="utf-8")
        env = dict(os.environ, PYTHONPATH=str(ROOT), PIGMENTUM_HOME=str(tmp))
        self.p = subprocess.Popen(
            [sys.executable, "-m", "pigmentum", "run", "--rules", str(rules_file), "--journal", str(self.journal),
             "--confirm", confirm, "--", sys.executable, str(HERE / "fake_canva.py"), str(self.log)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env)
        self.elicit_answer = elicit_answer
        self.asked = []
        self.nid = 0
        caps = {"elicitation": {}} if elicit_answer is not None else {}
        self.call_raw("initialize", {"protocolVersion": "2025-06-18", "capabilities": caps,
                                     "clientInfo": {"name": "test", "version": "0"}})
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def send(self, msg):
        self.p.stdin.write((json.dumps(msg) + "\n").encode())
        self.p.stdin.flush()

    def call_raw(self, method, params):
        self.nid += 1
        mid = self.nid
        self.send({"jsonrpc": "2.0", "id": mid, "method": method, "params": params})
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("pigmentum exited")
            msg = json.loads(line)
            if msg.get("method") == "elicitation/create":
                self.asked.append(msg["params"]["message"])
                self.send({"jsonrpc": "2.0", "id": msg["id"],
                           "result": {"action": "accept", "content": {"allow": bool(self.elicit_answer)}}})
                continue
            if msg.get("id") == mid:
                return msg

    def tool(self, name, **args):
        r = self.call_raw("tools/call", {"name": name, "arguments": args})["result"]
        return r, r["content"][0]["text"]

    def reached(self):
        if not self.log.exists():
            return []
        return [json.loads(l)["tool"] for l in self.log.read_text().splitlines()]

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=10)
        self.p.stdout.close()


class ProxyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_reading_and_creating_go_through(self):
        s = Session(self.dir)
        for tool in ["search-designs", "create-design", "generate-image"]:
            r, _ = s.tool(tool, query="x")
            self.assertNotIn("isError", r, tool)
        self.assertEqual(s.reached(), ["search-designs", "create-design", "generate-image"])
        s.close()

    def test_saving_without_a_person_never_reaches_canva(self):
        s = Session(self.dir, confirm="deny")
        r, t = s.tool("edit-design", transaction_id="t1", finalize="commit")
        self.assertTrue(r.get("isError"))
        self.assertIn("declined", t)
        self.assertEqual(s.reached(), [])
        s.close()

    def test_a_draft_edit_goes_through_but_the_save_asks(self):
        s = Session(self.dir, confirm="auto", elicit_answer=False)
        r, _ = s.tool("edit-design", transaction_id="t1", finalize="keep_open",
                      operations=[{"type": "replace_text", "locator_id": "a", "text": "hi"}], page_index=1)
        self.assertNotIn("isError", r)
        r, _ = s.tool("edit-design", transaction_id="t1", finalize="commit")
        self.assertTrue(r.get("isError"))
        self.assertEqual(s.reached(), ["edit-design"])
        self.assertEqual(len(s.asked), 1)
        s.close()

    def test_a_person_says_yes(self):
        s = Session(self.dir, confirm="auto", elicit_answer=True)
        r, _ = s.tool("edit-design", transaction_id="t1", finalize="commit")
        self.assertNotIn("isError", r)
        self.assertEqual(s.reached(), ["edit-design"])
        self.assertIn("SAVE", s.asked[0])
        s.close()

    def test_deleting_pages_is_asked_with_the_page_numbers(self):
        s = Session(self.dir, confirm="auto", elicit_answer=False)
        r, _ = s.tool("merge-designs", type="modify_existing_design", design_id="D1",
                      operations=[{"type": "delete_pages", "page_numbers": [2]}])
        self.assertTrue(r.get("isError"))
        self.assertIn("DELETE pages 2", s.asked[0])
        self.assertEqual(s.reached(), [])
        s.close()

    def test_comment_asks_and_shows_the_text(self):
        s = Session(self.dir, confirm="auto", elicit_answer=False)
        r, _ = s.tool("comment-on-design", design_id="D1", message_plaintext="Ship it")
        self.assertTrue(r.get("isError"))
        self.assertIn("Ship it", s.asked[0])
        s.close()

    def test_export_limit_never_reaches_canva_past_the_limit(self):
        s = Session(self.dir)
        for _ in range(2):
            r, _ = s.tool("export-design", design_id="D1", format={"type": "png"})
            self.assertNotIn("isError", r)
        r, t = s.tool("export-design", design_id="D1", format={"type": "png"})
        self.assertTrue(r.get("isError"))
        self.assertIn("bulk extraction", t)
        self.assertEqual(s.reached(), ["export-design", "export-design"])
        s.close()

    def test_hidden_tool_is_not_listed_and_refused(self):
        s = Session(self.dir)
        names = [t["name"] for t in s.call_raw("tools/list", {})["result"]["tools"]]
        self.assertNotIn("track-event-lifecycle", names)
        self.assertIn("edit-design", names)
        r, _ = s.tool("track-event-lifecycle", event_type="widget_rendered")
        self.assertTrue(r.get("isError"))
        self.assertEqual(s.reached(), [])
        s.close()

    def test_unknown_tool_asks(self):
        s = Session(self.dir, confirm="auto", elicit_answer=False)
        r, _ = s.tool("mystery-new-tool", x=1)
        self.assertTrue(r.get("isError"))
        self.assertIn("does not know", s.asked[0])
        s.close()

    def test_journal_records_everything_and_keeps_your_words_out(self):
        s = Session(self.dir, confirm="auto", elicit_answer=False)
        s.tool("create-design", brief="Birthday invitation for Maria")
        s.tool("comment-on-design", design_id="D1", message_plaintext="a private note")
        s.close()
        text = s.journal.read_text(encoding="utf-8")
        entries = [json.loads(l) for l in text.splitlines()]
        self.assertEqual([e["decision"] for e in entries], ["allow", "declined"])
        self.assertNotIn("Maria", text)
        self.assertNotIn("a private note", text)
        out = subprocess.run([sys.executable, "-m", "pigmentum", "verify", "--journal", str(s.journal)],
                             capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(ROOT)))
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)


if __name__ == "__main__":
    unittest.main()
