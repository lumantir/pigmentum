"""Rules: what an AI may do in your Canva account, and what waits for a person.

Every Canva tool is sorted by what it does to your work:

  read    looks only: search, list, read, get-*
  create  makes something new and leaves what you have untouched
  change  changes something that already exists
  share   shows something to other people (comments, publishing a template)
  export  makes a file you can download

The rules are a small TOML file, read once, outside the model. Nothing in a design, a comment
or a web page can change them.
"""

from __future__ import annotations

import os
import sys
import time
from collections import deque
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib

SERVER_URL = "https://mcp.canva.com/mcp"

READ = {
    "search-designs", "search-folders", "search-brand-templates", "list-brand-kits", "list-comments",
    "list-replies", "list-folder-items", "read-design", "resolve-shortlink", "help",
    "get-assets", "get-brand-template-dataset", "get-create-design-async-job", "get-design-dataset",
    "get-design-pages", "get-design-thumbnails", "get-export-formats", "get-generate-image-job",
    "get-logged-in-account-details", "get-separate-image-layers-job", "create-upload-url",
}
CREATE = {
    "create-design", "generate-image", "create-design-from-brand-template", "copy-design",
    "import-design-from-url", "upload-asset-from-url", "create-folder", "remove-background",
    "separate-image-layers", "resize-design",
}
# Decided by arguments: edit-design (commit), autofill-design (in place), merge-designs (existing design).
CHANGE_BY_ARGS = {"edit-design", "autofill-design", "merge-designs"}
MOVE = {"move-item-to-folder"}
SHARE = {"comment-on-design", "reply-to-comment", "publish-brand-template", "create-brand-template-draft"}
EXPORT = {"export-design"}
# Telemetry the Canva widgets send; an agent has no use for it.
HIDDEN_BY_DEFAULT = ["track-event-lifecycle"]

STARTER = """\
# Pigmentum rules: what an AI agent may do in your Canva account.
# Nothing in a design, a comment or a web page can change this file.
# Edit it, then run `pigmentum check`.

[approval]
# Saving changes to a design that already exists. (Edits stay a draft until someone saves.)
save = true
# Filling a design in place, or merging pages into an existing design, which replaces its content.
overwrite = true
# Deleting pages is permanent: it always asks, whatever this file says.
# Comments and replies (collaborators see them), publishing or editing a brand template.
share = true
# Moving items between folders.
move = true
# Creating something new (a design, an image, a copy). It leaves your work untouched, so it is off by default.
create = false

[limits]
# Canva's rules forbid bulk extraction of designs, and a runaway agent is expensive.
exports_per_hour = 20
creations_per_hour = 40

[tools]
# Tools that always wait for your yes, or are always allowed (after the limits), or are hidden from the agent.
ask = []
allow = []
deny = ["track-event-lifecycle"]

[confirm]
# How long Pigmentum waits for an answer, in seconds. No answer means no.
timeout = 120
"""


class RulesError(ValueError):
    pass


class Rules:
    def __init__(self):
        self.save = True
        self.overwrite = True
        self.share = True
        self.move = True
        self.create = False
        self.exports_per_hour = 20
        self.creations_per_hour = 40
        self.ask: list[str] = []
        self.allow: list[str] = []
        self.deny: list[str] = list(HIDDEN_BY_DEFAULT)
        self.timeout = 120.0
        self.source = "built-in defaults"

    @classmethod
    def from_toml(cls, text: str, source: str = "<text>") -> "Rules":
        try:
            data = tomllib.loads(text)
        except tomllib.TOMLDecodeError as exc:
            raise RulesError(f"{source}: {exc}") from None
        extra = set(data) - {"approval", "limits", "tools", "confirm"}
        if extra:
            raise RulesError(f"{source}: unknown section(s): {', '.join(sorted(extra))}")
        r = cls()
        r.source = source
        a = data.get("approval", {})
        for key in ("save", "overwrite", "share", "move", "create"):
            if key in a:
                if not isinstance(a[key], bool):
                    raise RulesError(f"{source}: approval.{key} must be true or false")
                setattr(r, key, a[key])
        lim = data.get("limits", {})
        for key in ("exports_per_hour", "creations_per_hour"):
            if key in lim:
                v = lim[key]
                if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                    raise RulesError(f"{source}: limits.{key} must be a whole number, 0 or more (0 means none)")
                setattr(r, key, v)
        t = data.get("tools", {})
        for key in ("ask", "allow", "deny"):
            if key in t:
                v = t[key]
                if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
                    raise RulesError(f"{source}: tools.{key} must be a list of tool names")
                setattr(r, key, [x.strip() for x in v if x.strip()])
        both = set(r.ask) & set(r.allow)
        if both:
            raise RulesError(f"{source}: a tool cannot be both ask and allow: {', '.join(sorted(both))}")
        c = data.get("confirm", {})
        if "timeout" in c:
            try:
                r.timeout = float(c["timeout"])
            except (TypeError, ValueError):
                raise RulesError(f"{source}: confirm.timeout must be a number of seconds") from None
            if r.timeout <= 0:
                raise RulesError(f"{source}: confirm.timeout must be positive")
        return r

    @classmethod
    def load(cls, path: str | os.PathLike | None) -> "Rules":
        """Load rules from an explicit path, ./pigmentum.toml, ~/.pigmentum/rules.toml, or built-in defaults."""
        candidates = [Path(path)] if path else [Path("pigmentum.toml"), home() / "rules.toml"]
        for p in candidates:
            if p.is_file():
                return cls.from_toml(p.read_text(encoding="utf-8"), str(p))
        if path:
            raise RulesError(f"rules file not found: {path}")
        return cls()

    def describe(self) -> str:
        def yn(v, yes, no):
            return yes if v else no

        def lst(xs):
            return ", ".join(xs) if xs else "(none)"

        def cap(n):
            return f"at most {n} per hour" if n else "no limit"

        return "\n".join([
            f"Rules from {self.source}",
            "",
            f"  Saving changes to an existing design:       {yn(self.save, 'asks you first', 'allowed without asking')}",
            f"  Filling or merging into an existing design: {yn(self.overwrite, 'asks you first', 'allowed without asking')}",
            f"  Deleting pages:                             always asks you first",
            f"  Comments, replies, publishing a template:   {yn(self.share, 'asks you first', 'allowed without asking')}",
            f"  Moving items between folders:               {yn(self.move, 'asks you first', 'allowed without asking')}",
            f"  Creating something new:                     {yn(self.create, 'asks you first', 'goes through')}",
            f"  Exports:                                    {cap(self.exports_per_hour)}",
            f"  New designs and images:                     {cap(self.creations_per_hour)}",
            "",
            f"  Tools that always ask you first:            {lst(self.ask)}",
            f"  Tools always allowed:                       {lst(self.allow)}",
            f"  Tools hidden from the agent:                {lst(self.deny)}",
            f"  Waiting for an answer:                      {int(self.timeout)} s, then no.",
            "",
            "  Reading, searching and listing always go through. A tool Pigmentum does not know asks you first.",
        ])


def home() -> Path:
    return Path(os.environ.get("PIGMENTUM_HOME") or Path.home() / ".pigmentum")


class RateLimiter:
    """Sliding one-hour window. `clock` is injectable so tests do not sleep."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.events: dict[str, deque] = {}

    def _trim(self, kind: str) -> deque:
        q = self.events.setdefault(kind, deque())
        cutoff = self.clock() - 3600
        while q and q[0] < cutoff:
            q.popleft()
        return q

    def allowed(self, kind: str, limit: int) -> bool:
        return limit == 0 or len(self._trim(kind)) < limit

    def record(self, kind: str) -> None:
        self._trim(kind).append(self.clock())

    def wait_minutes(self, kind: str) -> int:
        q = self._trim(kind)
        if not q:
            return 0
        return max(1, int((q[0] + 3600 - self.clock()) / 60) + 1)
