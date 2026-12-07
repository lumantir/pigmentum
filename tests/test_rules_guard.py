import unittest

from pigmentum.guard import Guard
from pigmentum.rules import RateLimiter, Rules, RulesError


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def guard(toml="", clock=None):
    return Guard(Rules.from_toml(toml), RateLimiter(clock or Clock()))


class Reading(unittest.TestCase):
    def test_reading_always_goes_through(self):
        g = guard()
        for tool in ["search-designs", "list-folder-items", "read-design", "get-design-pages",
                     "get-logged-in-account-details", "list-comments", "help"]:
            self.assertEqual(g.decide(tool, {}).action, "allow", tool)

    def test_names_are_normalised(self):
        g = guard()
        self.assertEqual(g.decide("mcp__canva__search_designs", {}).action, "allow")
        self.assertEqual(g.decide("edit_design", {"finalize": "commit", "transaction_id": "t1"}).action, "ask")

    def test_hidden_tool(self):
        self.assertEqual(guard().decide("track-event-lifecycle", {}).action, "deny")


class Creating(unittest.TestCase):
    def test_new_things_go_through_by_default(self):
        g = guard()
        for tool in ["create-design", "generate-image", "resize-design", "copy-design", "create-folder"]:
            self.assertEqual(g.decide(tool, {"brief": "x"}).action, "allow", tool)

    def test_new_things_can_ask(self):
        d = guard("[approval]\ncreate = true").decide("create-design", {"brief": "a poster"})
        self.assertEqual(d.action, "ask")
        self.assertIn("a poster", d.question)

    def test_creation_limit(self):
        clock = Clock()
        g = guard("[limits]\ncreations_per_hour = 2", clock)
        for _ in range(2):
            d = g.decide("create-design", {})
            self.assertEqual(d.action, "allow")
            g.sent(d)
        self.assertEqual(g.decide("generate-image", {}).action, "deny")
        clock.t += 3601
        self.assertEqual(g.decide("generate-image", {}).action, "allow")


class Changing(unittest.TestCase):
    def test_a_draft_is_not_a_save(self):
        g = guard()
        ops = [{"type": "replace_text", "locator_id": "a", "text": "hello"}]
        self.assertEqual(g.decide("edit-design", {"transaction_id": "t", "operations": ops,
                                                  "finalize": "keep_open", "page_index": 1}).action, "allow")
        self.assertEqual(g.decide("edit-design", {"transaction_id": "t", "operations": ops}).action, "allow")
        self.assertEqual(g.decide("edit-design", {"transaction_id": "t", "finalize": "cancel"}).action, "allow")

    def test_saving_asks(self):
        d = guard().decide("edit-design", {"transaction_id": "t1", "finalize": "commit"})
        self.assertEqual(d.action, "ask")
        self.assertIn("SAVE", d.question)

    def test_a_call_without_finalize_and_without_operations_is_treated_as_a_save(self):
        self.assertEqual(guard().decide("edit-design", {"transaction_id": "t1"}).action, "ask")

    def test_saving_can_be_switched_off(self):
        g = guard("[approval]\nsave = false")
        self.assertEqual(g.decide("edit-design", {"transaction_id": "t", "finalize": "commit"}).action, "allow")

    def test_autofill_in_place_overwrites(self):
        g = guard()
        self.assertEqual(g.decide("autofill-design", {"design_id": "D1", "update_in_place": True, "data": {}}).action, "ask")
        self.assertEqual(g.decide("autofill-design", {"brand_template_id": "B1", "data": {}}).action, "allow")

    def test_merge_into_an_existing_design_asks(self):
        ops = [{"type": "insert_pages", "source": {"type": "design", "design_id": "D2"}}]
        g = guard()
        self.assertEqual(g.decide("merge-designs", {"type": "modify_existing_design", "design_id": "D1",
                                                    "operations": ops}).action, "ask")
        self.assertEqual(g.decide("merge-designs", {"type": "create_new_design", "title": "t",
                                                    "operations": ops}).action, "allow")

    def test_deleting_pages_always_asks_even_with_everything_off(self):
        g = guard("[approval]\nsave=false\noverwrite=false\nshare=false\nmove=false\n[tools]\nallow=[\"merge-designs\"]")
        d = g.decide("merge-designs", {"type": "modify_existing_design", "design_id": "D1",
                                       "operations": [{"type": "delete_pages", "page_numbers": [3, 4]}]})
        self.assertEqual(d.action, "ask")
        self.assertIn("DELETE pages 3, 4", d.question)
        self.assertIn("permanent", d.question)

    def test_moving_items(self):
        self.assertEqual(guard().decide("move-item-to-folder", {"item_id": "I", "to_folder_id": "F"}).action, "ask")
        self.assertEqual(guard("[approval]\nmove=false").decide("move-item-to-folder", {}).action, "allow")


class Sharing(unittest.TestCase):
    def test_comments_and_publishing_ask(self):
        g = guard()
        d = g.decide("comment-on-design", {"design_id": "D1", "message_plaintext": "Looks great!"})
        self.assertEqual(d.action, "ask")
        self.assertIn("Looks great!", d.question)
        self.assertEqual(g.decide("reply-to-comment", {"design_id": "D1", "comment_id": "c", "message_plaintext": "x"}).action, "ask")
        d = g.decide("publish-brand-template", {"design_id": "D1"})
        self.assertEqual(d.action, "ask")
        self.assertIn("whole organization", d.question)

    def test_sharing_can_be_switched_off(self):
        self.assertEqual(guard("[approval]\nshare = false").decide("comment-on-design", {}).action, "allow")


class Exporting(unittest.TestCase):
    def test_export_limit(self):
        clock = Clock()
        g = guard("[limits]\nexports_per_hour = 3", clock)
        for _ in range(3):
            d = g.decide("export-design", {"design_id": "D1", "format": {"type": "png"}})
            self.assertEqual(d.action, "allow")
            g.sent(d)
        d = g.decide("export-design", {"design_id": "D1"})
        self.assertEqual(d.action, "deny")
        self.assertIn("bulk extraction", d.reason)
        clock.t += 1800
        self.assertEqual(g.decide("export-design", {}).action, "deny")
        clock.t += 1801
        self.assertEqual(g.decide("export-design", {}).action, "allow")

    def test_zero_means_no_limit(self):
        g = guard("[limits]\nexports_per_hour = 0")
        for _ in range(50):
            d = g.decide("export-design", {})
            self.assertEqual(d.action, "allow")
            g.sent(d)


class Overrides(unittest.TestCase):
    def test_unknown_tools_ask(self):
        d = guard().decide("mystery-new-tool", {"x": 1})
        self.assertEqual(d.action, "ask")
        self.assertIn("does not know", d.question)

    def test_tool_overrides(self):
        g = guard('[tools]\nask = ["search-designs"]\nallow = ["comment-on-design", "mystery-new-tool"]\ndeny = ["export-design"]')
        self.assertEqual(g.decide("search-designs", {}).action, "ask")
        self.assertEqual(g.decide("comment-on-design", {}).action, "allow")
        self.assertEqual(g.decide("mystery-new-tool", {}).action, "allow")
        self.assertEqual(g.decide("export-design", {}).action, "deny")


class RulesFile(unittest.TestCase):
    def test_bad_rules_are_rejected(self):
        for bad in ['[oops]\nx=1', '[approval]\nsave="yes"', '[limits]\nexports_per_hour=-1',
                    '[limits]\nexports_per_hour=true', '[tools]\nask="x"', '[confirm]\ntimeout=0',
                    '[tools]\nask=["a"]\nallow=["a"]']:
            with self.assertRaises(RulesError, msg=bad):
                Rules.from_toml(bad)

    def test_starter_file_parses_to_the_defaults(self):
        from pigmentum.rules import STARTER
        r = Rules.from_toml(STARTER)
        d = Rules()
        self.assertEqual((r.save, r.overwrite, r.share, r.move, r.create, r.exports_per_hour, r.deny),
                         (d.save, d.overwrite, d.share, d.move, d.create, d.exports_per_hour, d.deny))


if __name__ == "__main__":
    unittest.main()