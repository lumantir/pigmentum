<p align="center"><img src="https://raw.githubusercontent.com/lumantir/.github/main/assets/olho.gif" width="96" alt="Pigmentum"></p>

<h1 align="center">Pigmentum</h1>
<p align="center"><b>Let any AI use Canva. You approve.</b><br>A guard between any AI and your Canva account, by Lumantir.</p>
<p align="center"><a href="README.pt.md">Leia em português</a> · <a href="SETUP.md">Setup (for an AI)</a> · <a href="MANIFESTO.md">Manifesto</a> · <a href="bench/results.md">Live test</a></p>

---

Canva's official MCP server lets an AI agent create, edit, resize and export designs in your account. Any agent that
speaks MCP can use it. Pigmentum makes sure that **creating is easy and changing your work is not**: saving over a
design, deleting pages, commenting, publishing a template and moving items wait for your yes, enforced in code outside
the AI. No answer means no.

It sits between any MCP client (Claude Code, Claude Desktop, Cursor, Codex, VS Code, DeepSeek Harness, your own agent)
and Canva's server. It changes neither. It runs on your machine as one small Python process, with no dependencies on
Python 3.11+. No server of ours, no key, no account but your own.

## Let your AI set itself up

Paste this to any AI agent that can run commands and edit its own settings:

```
Connect Canva to yourself using Pigmentum.
1. Read https://github.com/lumantir/pigmentum/blob/main/SETUP.md
2. Work out which AI client you are running in and use that section.
3. Before changing any config file, show me the exact change and wait for my yes.
4. Never ask me for a password or token: the Canva sign-in happens in my browser.
5. When it works, list the Canva tools you can now see, then stop and wait.
```

[`SETUP.md`](SETUP.md) is written for the AI: the steps, the config for each client, and the rules it should follow
once connected. An AI that cannot run commands is told to say so and hand you the steps.

## Or by hand

```
pip install pigmentum
pigmentum init        # writes ~/.pigmentum/rules.toml
pigmentum check       # your rules, in plain words
```

Needs Python 3.10+ and Node.js 18+ (Pigmentum starts [`mcp-remote`](https://www.npmjs.com/package/mcp-remote) with
`npx`, which handles Canva's sign-in in your browser; the token stays in `~/.mcp-auth`). Then add one server to your
client, always command `pigmentum`, arguments `run`:

| Client | How |
|---|---|
| Claude Code | `claude mcp add canva -- pigmentum run` |
| Claude Desktop | [`examples/claude_desktop_config.json`](examples/claude_desktop_config.json) |
| Cursor | [`examples/cursor-mcp.json`](examples/cursor-mcp.json) in `~/.cursor/mcp.json` |
| Codex | [`examples/codex-config.toml`](examples/codex-config.toml) in `~/.codex/config.toml` |
| VS Code | [`examples/vscode-mcp.json`](examples/vscode-mcp.json) in `.vscode/mcp.json` |
| DeepSeek Harness | **Plugins** > **Add plugin** > [`integrations/deepseek-harness-guarded`](integrations/deepseek-harness-guarded) |
| Anything else | a stdio MCP server named `canva`, command `pigmentum`, args `["run"]` |

**Tested:** the guard against the real Canva server on Windows (see the live test), and the plain DeepSeek Harness
bundle. **Not tested:** every client's configuration above, which is written from their documentation, and the guarded
DeepSeek Harness bundle. If a client's documented format differs from the example, follow the client.

## Rules in a dozen lines

```toml
[approval]
save = true        # saving changes to an existing design asks
overwrite = true   # filling a design in place, or merging pages into one, asks
share = true       # comments, replies, publishing or editing a brand template ask
move = true        # moving items between folders asks
create = false     # something new leaves your work untouched, so it goes through

[limits]
exports_per_hour = 20
creations_per_hour = 40

[tools]
ask = []           # tools that always ask
allow = []         # tools always allowed
deny = ["track-event-lifecycle"]   # hidden from the agent

[confirm]
timeout = 120      # seconds; silence means no
```

Deleting pages is permanent, so it always asks, whatever the file says. Reading, searching and listing always go
through. A Canva tool Pigmentum does not know asks first.

## What it does

| | What Pigmentum does |
|---|---|
| **Create** | New designs, images, copies, resized versions and folders go through. Asking is off by default; capped per hour. |
| **Save** | An edit stays a draft; saving it permanently shows what will be saved and waits. |
| **Overwrite and delete** | Filling a design in place, merging into an existing design and deleting pages (with the page numbers) wait. |
| **Share** | A comment or reply, which everyone with access reads, shows its exact words and waits. Publishing a brand template waits. |
| **Export** | Allowed, up to your hourly limit. Canva forbids bulk extraction of designs, and so does this. |
| **How it asks** | Inside your AI client if it supports MCP elicitation; otherwise a small window on your screen; otherwise the answer is no. |
| **What remains** | `~/.pigmentum/journal.jsonl`: one line per action, hash-chained (`pigmentum log`, `pigmentum verify`). What the agent wrote is kept as a fingerprint, never as text. |

The agent is told why it was stopped and not to work around it.

## Use

Ask in plain language:

- "Create a vertical Instagram post announcing my talk on Saturday at 5 pm."
- "Make a 10-slide presentation about our quarterly results, with a dark theme."
- "Replace the footer text of my latest design, show me the result, and save it if I say yes."
- "Resize my poster to a square post and put the copy in a new folder called Campaign."

## The live test

[`bench/live_canva.py`](bench/live_canva.py) drives the real Canva MCP server through `mcp-remote`, with Pigmentum in
between, built to leave your account as it found it. First run, Windows, Node 24, mcp-remote 0.18.0:

| Action | Result |
|---|---|
| Canva's tool list | 40 tools, none Pigmentum does not know; the telemetry tool is hidden |
| Search designs | went through |
| A read the rules said to ask about | person said yes: went through |
| Save a draft | person said no: **refused**, never reached Canva |
| Comment on a design | person said no: **refused**, never reached Canva |
| Delete a page | person said no: **refused**, never reached Canva |
| Two exports with a limit of 1 | first sent (Canva rejected the made-up id), second **refused by the limit** |
| `pigmentum verify` | 7 entries, chain intact |

Refused calls answer in under 15 ms. Full output: [`bench/results.md`](bench/results.md). 37 tests with a fake Canva
server: `python -m unittest discover -s tests`.

## What it does not do

- **It decides by tool and arguments, not by what a design says.** A new design can contain anything.
- **It cannot undo.** Once you say yes, Canva does what was asked.
- **Its table of Canva tools comes from one session** (40 tools). A tool Canva adds later asks first until Pigmentum
  learns it.
- **A draft edit is not asked about.** `edit-design` with `keep_open` changes only a draft; the save (`commit`) asks. If
  a call arrives with no `finalize` and no operations, it is treated as a save. This follows Canva's documented
  behavior; if Canva changes it, this can be wrong.
- **Sign-in is `mcp-remote`'s.** Canva's documentation describes registering an application for sign-in; it worked
  through `mcp-remote` 0.18.0 in the test. A client that cannot complete that sign-in cannot use Pigmentum.
- **Asking needs a way to ask.** With no elicitation in the client and no desktop for the window, every question is
  answered no.
- **The journal reveals tampering but does not prevent a full rewrite.** Copy the head (`pigmentum verify`) somewhere
  else now and then.
- **Tested on Windows with Python 3.12 only.**

## Without the guard

For DeepSeek Harness, the plain connection is the bundle in this repository's root:

```sh
dsh plugin add github:lumantir/pigmentum
```

It starts `mcp-remote` against Canva with nothing between. Edits still open a draft and Canva's tool instructions ask
the agent to show a preview before saving, but nothing stops an agent that ignores them. The guarded bundle is the
one that does.

## Canva

"Canva" is a trademark of Canva Pty Ltd. This project is not affiliated with or endorsed by Canva. Canva's
[developer terms](https://www.canva.dev/docs/apps/mcp/prohibited-use/) apply to your use of its MCP server: no bulk
extraction, no reverse-engineering, no competing product, no AI training. Resizing, autofill and brand kits need a paid
Canva plan.

## The family

Pigmentum is a separate tool from Lumantir and depends on none of the others. Lumantir's open projects on who
controls an institution's AI are [VelumOS](https://github.com/lumantir/velumos),
[Dominium](https://github.com/lumantir/dominium), [Capistrum](https://github.com/lumantir/capistrum),
[Probum](https://github.com/lumantir/probum), [Archivum](https://github.com/lumantir/archivum) and
[Tutela](https://github.com/lumantir/tutela).

## Support

Pigmentum is open and runs on your own machine; nothing about it depends on a Lumantir server. If it is useful to you,
you can support the work at https://lumantir.com/en/donate/

## License

MIT. See [LICENSE](LICENSE).

---

<p align="center">
<a href="https://lumantir.com">lumantir.com</a> · <a href="https://github.com/lumantir">github.com/lumantir</a> · <a href="mailto:contact@lumantir.com">contact@lumantir.com</a>
</p>
