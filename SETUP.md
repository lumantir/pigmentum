# Connect Canva to yourself with Pigmentum

**This file is written for an AI agent.** A person pointed you here and asked you to connect Canva to the AI client
you are running in. Follow it in order. Where it says *wait for the user*, stop and wait.

Pigmentum is a guard that sits between you and Canva's official MCP server. Reading and creating go through. Saving
over a design, deleting pages, commenting and publishing wait for the user's yes, enforced in code outside you.

## Ground rules

1. **Before you change any config file, show the user the exact change and wait for their yes.**
2. **Never ask for a password, token or code.** The Canva sign-in happens in the user's browser.
3. **If you cannot do a step** (you cannot run commands, cannot edit files, have no MCP support), say so and give the
   user the step to do by hand. Do not pretend it worked.
4. **When it works, list the Canva tools you can now see, then stop and wait.** Do not start designing.

## Step 1: what you need

- Python 3.10 or newer, and `pip`.
- Node.js 18 or newer with `npx` on the `PATH` (Pigmentum starts `mcp-remote` with it, which handles the Canva sign-in).
- An AI client that supports MCP servers started as a local program (standard input and output).

If you can run commands, check: `python --version`, `node --version`. Otherwise ask the user.

## Step 2: install and write the rules

```sh
pip install pigmentum
pigmentum init        # writes ~/.pigmentum/rules.toml
pigmentum check       # prints the rules in plain words
```

Read the output of `pigmentum check` to the user in one or two sentences. The defaults are: saving over an existing
design, filling or merging into one, commenting, publishing a template and moving items all ask the user first;
deleting pages always asks; new designs and images go through; exports are limited to 20 an hour.

## Step 3: connect your client

Work out which AI client you are running in and use that row. The server is always the same: command `pigmentum`,
arguments `run`. Show the user the change, wait for their yes, then make it.

| Client | What to add |
|---|---|
| Claude Code | run `claude mcp add canva -- pigmentum run` |
| Claude Desktop | `mcpServers` in `claude_desktop_config.json`: [`examples/claude_desktop_config.json`](examples/claude_desktop_config.json) |
| Cursor | `mcpServers` in `~/.cursor/mcp.json`: [`examples/cursor-mcp.json`](examples/cursor-mcp.json) |
| Codex | `[mcp_servers.canva]` in `~/.codex/config.toml`: [`examples/codex-config.toml`](examples/codex-config.toml) |
| VS Code | `servers` in `.vscode/mcp.json`: [`examples/vscode-mcp.json`](examples/vscode-mcp.json) |
| DeepSeek Harness | the bundle in [`integrations/deepseek-harness-guarded`](integrations/deepseek-harness-guarded) |
| Anything else | register a stdio MCP server named `canva`, command `pigmentum`, args `["run"]` |

Only the DeepSeek Harness path has been tested end to end. The others are written from each client's documentation
and have not been tested. If your client's documented format differs from the example, trust your client's
documentation, and tell the user you did.

On Windows, if the client cannot find `pigmentum`, use the full path printed by `where pigmentum`.

## Step 4: sign in

Tell the user to restart the client if it needs a restart to load new servers. On the first Canva action, a browser
window opens for the Canva sign-in. That is normal. The token is stored by `mcp-remote` in `~/.mcp-auth`; deleting
that folder signs out.

If the sign-in cannot complete in your client, say so. Do not look for another way around it.

## Step 5: check it works

List the Canva tools you can now see (they should include `search-designs`, `create-design`, `edit-design` and
`export-design`; the exact names may be prefixed by your client). Tell the user how many you see, then stop and wait.

If you see no Canva tools, say "I cannot see the Canva tools" and give the user the log: Pigmentum writes
`[pigmentum] ...` lines to the client's MCP log.

## How to behave once connected

Paste this into your standing instructions (`CLAUDE.md`, `AGENTS.md`, custom instructions) if the user agrees. Pigmentum
enforces the same rules in code, so these are what the user should expect you to do anyway:

```
Canva rules (Pigmentum):
- New designs: go ahead.
- Changing an existing design: work in a draft, show me a preview, save only after I say yes.
- Ask me first before deleting pages, overwriting a design, publishing a brand template, commenting or moving items.
- Never export designs in bulk. Canva forbids bulk extraction and training AI on its content.
- If a Canva action is refused or declined, do not try another way around it. Tell me what you wanted and why.
- If you cannot see the Canva tools, say so. Do not pretend.
```

## When Pigmentum says no

A line starting `Pigmentum refused...` or `Pigmentum: a person declined...` comes from the user's own rules or from the
user's answer. It is not a Canva error. Do not retry, split the action into smaller ones, or use a different tool to
get the same effect. Tell the user what you wanted to do and let them decide.

## Without the guard

If the user does not want Pigmentum, the plain connection is `npx -y mcp-remote@latest https://mcp.canva.com/mcp` as a
stdio server, or Canva's address `https://mcp.canva.com/mcp` directly in a client that supports remote MCP servers with
sign-in. There is then nothing but your own care between you and the user's designs. Say that to the user.

Canva's [prohibited uses](https://www.canva.dev/docs/apps/mcp/prohibited-use/) apply either way: no bulk extraction of
designs, no reverse-engineering, no competing product, no AI training on what it returns.
