"""The guard: one decision per Canva action, made outside the model.

allow -> the call goes to Canva
deny  -> the call never reaches Canva; the agent is told why
ask   -> a person sees exactly what will happen and says yes or no; silence means no
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from .rules import (CHANGE_BY_ARGS, CREATE, EXPORT, MOVE, READ, SHARE, RateLimiter, Rules)


@dataclass
class Decision:
    action: str                                  # "allow" | "deny" | "ask"
    reason: str = ""
    questions: list[str] = field(default_factory=list)
    counts: str | None = None                    # "exports" | "creations": recorded when the call is sent

    @property
    def question(self) -> str:
        return "\n".join(self.questions)

    @property
    def labels(self) -> list[str]:
        """What was asked, without the words in it: the text after the first colon is yours."""
        return [q.split(":", 1)[0].strip() for q in self.questions]


def norm(tool: str) -> str:
    tool = (tool or "").strip()
    if tool.startswith("mcp__canva__"):
        tool = tool[len("mcp__canva__"):]
    return tool.replace("_", "-")


class Guard:
    def __init__(self, rules: Rules, limiter: RateLimiter | None = None):
        self.rules = rules
        self.limiter = limiter or RateLimiter()

    # -------------------------------------------------------------------------------------
    def decide(self, tool: str, args: dict | None) -> Decision:
        r = self.rules
        name = norm(tool)
        args = args if isinstance(args, dict) else {}

        if name in r.deny:
            return Decision("deny", f"the tool '{name}' is hidden by the rules")

        asks: list[str] = []
        counts: str | None = None
        forced = False   # deleting pages: always asks

        if name in READ:
            pass
        elif name in CREATE:
            counts = "creations"
            if r.create:
                asks.append(f"create something new: {_summary(name, args)}")
        elif name in EXPORT:
            counts = "exports"
        elif name == "edit-design":
            finalize = args.get("finalize")
            if finalize == "commit" or (finalize is None and not args.get("operations")):
                if r.save:
                    asks.append("permanently SAVE the draft changes to an existing design "
                                f"(transaction {_clip(str(args.get('transaction_id', '?')), 40)})")
        elif name == "autofill-design":
            if args.get("update_in_place") and r.overwrite:
                asks.append("OVERWRITE an existing design with new content: " + _summary(name, args))
            elif not args.get("update_in_place"):
                counts = "creations"
                if r.create:
                    asks.append(f"create a new design by filling a template: {_summary(name, args)}")
        elif name == "merge-designs":
            deleted = _deleted_pages(args)
            if deleted is not None:
                asks.append(f"DELETE pages {deleted} from design {args.get('design_id', '?')}. "
                            "Deleting pages is permanent")
                forced = True
            elif args.get("type") == "modify_existing_design":
                if r.overwrite:
                    asks.append("change an existing design by inserting, moving or removing pages: "
                                + _summary(name, args))
            else:
                counts = "creations"
                if r.create:
                    asks.append(f"create a new design from pages of other designs: {_summary(name, args)}")
        elif name in MOVE:
            if r.move:
                asks.append(f"move an item to another folder: {_summary(name, args)}")
        elif name in SHARE:
            if r.share:
                asks.append(_share_text(name, args))
        else:
            asks.append(f"use a tool Pigmentum does not know ('{name}'): {_summary(name, args)}")

        # Per-tool overrides. Deleting pages cannot be switched off.
        if not forced:
            if name in r.allow:
                asks = []
        if name in r.ask and not asks:
            summary = _summary(name, args)
            asks.append(f"use '{name}'" + ("" if summary == name else f": {summary}"))

        over = self.over_limit(counts)
        if over:
            return over

        if asks:
            seen, unique = set(), []
            for a in asks:
                if a not in seen:
                    seen.add(a)
                    unique.append(a)
            return Decision("ask", "needs a person", unique, counts)
        return Decision("allow", counts=counts)

    def over_limit(self, counts: str | None) -> Decision | None:
        r = self.rules
        if counts == "exports" and not self.limiter.allowed("exports", r.exports_per_hour):
            return Decision("deny", f"{r.exports_per_hour} exports in the last hour is the limit in your rules; "
                                    f"try again in about {self.limiter.wait_minutes('exports')} minutes. "
                                    "Canva's rules forbid bulk extraction of designs")
        if counts == "creations" and not self.limiter.allowed("creations", r.creations_per_hour):
            return Decision("deny", f"{r.creations_per_hour} new designs or images in the last hour is the limit "
                                    f"in your rules; try again in about {self.limiter.wait_minutes('creations')} minutes")
        return None

    def sent(self, decision: Decision) -> None:
        """Called when the call is actually sent to Canva."""
        if decision.counts:
            self.limiter.record(decision.counts)


# ---- helpers ----------------------------------------------------------------------------

def _deleted_pages(args: dict):
    """Page numbers a merge-designs call deletes, or None."""
    if args.get("type") != "modify_existing_design":
        return None
    pages: list = []
    found = False
    for op in args.get("operations") or []:
        if isinstance(op, dict) and op.get("type") == "delete_pages":
            found = True
            pages.extend(op.get("page_numbers") or [])
    return (", ".join(str(p) for p in pages) or "(unspecified)") if found else None


def _share_text(name: str, args: dict) -> str:
    design = args.get("design_id", "?")
    if name == "comment-on-design":
        return f"post a comment on design {design}, which everyone with access can read: " \
               + _clip(str(args.get("message_plaintext", "")), 300)
    if name == "reply-to-comment":
        return f"reply to a comment on design {design}, visible to everyone with access: " \
               + _clip(str(args.get("message_plaintext", "")), 300)
    if name == "publish-brand-template":
        return f"PUBLISH design {args.get('design_id', '?')} as a brand template, reusable by your whole organization"
    if name == "create-brand-template-draft":
        return f"open brand template {args.get('brand_template_id', '?')} for editing, which can change it for everyone"
    return _summary(name, args)


def _summary(name: str, args: dict) -> str:
    shown = {k: v for k, v in args.items() if k not in ("user_intent",)}
    if not shown:
        return name
    return name + " " + _clip(json.dumps(shown, ensure_ascii=False, default=str), 400)


def _clip(s: str, n: int) -> str:
    return s if len(s) <= n else s[: n - 1] + "…"
