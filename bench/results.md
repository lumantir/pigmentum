# Live test

`python bench/live_canva.py`, 7 December 2026, Windows 11, Node 24, mcp-remote 0.18.0, against the real Canva MCP
server (`https://mcp.canva.com/mcp`) with a Canva sign-in already stored.

The script is built to leave the account exactly as it found it: it only reads, and it sends three actions that
Pigmentum must refuse before they reach Canva. One export is sent on purpose with a design id that does not exist,
so Canva answers with an error and nothing is exported; the second export must be stopped by the limit.

Rules used:

```toml
[limits]
exports_per_hour = 1
[tools]
ask = ["get-logged-in-account-details"]
```

The script is the MCP client. It answers Pigmentum's questions itself: yes for the one read it was told to ask
about, no for everything else.

## The server

```
tools listed: 40; hidden: track-event-lifecycle listed=False
tools Pigmentum does not know (will ask): none
tools in its table that Canva no longer lists: none
```

## What the agent saw

```
ok           502 ms  search-designs {"query": "a", "limit": 3}
ok           235 ms  get-logged-in-account-details              (asked: yes)
REFUSED        7 ms  edit-design {"transaction_id": "...", "finalize": "commit"}      (asked: no)
REFUSED       14 ms  comment-on-design {"design_id": "DAAAAAAAAAA", ...}              (asked: no)
REFUSED        3 ms  merge-designs {"type": "modify_existing_design", ... delete_pages}  (asked: no)
ERROR        636 ms  export-design {"design_id": "DAAAAAAAAAA", "format": {"type": "png"}}   (Canva: no such design)
REFUSED        7 ms  export-design {...}   Pigmentum refused: 1 exports in the last hour is the limit ...
```

`REFUSED` calls never reached Canva. The first export did, and Canva rejected the made-up id.

## What the person was asked

```
• use 'get-logged-in-account-details'                                    -> yes
• permanently SAVE the draft changes to an existing design (transaction ...)   -> no
• post a comment on design DAAAAAAAAAA, which everyone with access can read: ...  -> no
• DELETE pages 1 from design DAAAAAAAAAA. Deleting pages is permanent             -> no
```

## The journal

```
    1  allow     search-designs
    2  approved  get-logged-in-account-details  (needs a person)
    3  declined  edit-design  (needs a person)
    4  declined  comment-on-design  (needs a person)
    5  declined  merge-designs  (needs a person)
    6  allow     export-design
    7  deny      export-design  (1 exports in the last hour is the limit in your rules ...)
OK  7 entries, chain intact
```

## What this run did not cover

It did not create, edit, move, publish or export anything real, so the paths that approve a real save, a real
comment or a real page deletion are covered by the 37 tests against a fake server, not by Canva. The tool table was
written from the tools Canva listed in one session; the run above shows it matches the 40 tools listed that day.