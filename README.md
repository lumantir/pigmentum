<p align="center"><img src="icon.svg" width="96" alt="Pictor"></p>

<h1 align="center">Pictor</h1>
<p align="center"><b>The AI designs. You approve.</b><br>Canva inside DeepSeek Harness, by Lumantir.</p>
<p align="center"><a href="README.pt.md">Leia em português</a> · <a href="MANIFESTO.md">Manifesto</a> · <a href="MANIFESTO.pt.md">Manifesto (PT)</a></p>

---

Pictor connects [Canva's official MCP server](https://www.canva.dev/docs/apps/mcp/) to [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness), so the agent can work in your Canva account: create designs from a brief, generate images, edit text and images in existing designs, resize, organise folders and export PNG, JPG, PDF, PPTX or MP4.

**It creates and edits. It does not save over your work on its own.** Changes to an existing design open a draft, the agent shows you a preview, and nothing is saved until you say yes.

It is a configuration-only DSH bundle. It adds no code of its own: it starts the [`mcp-remote`](https://www.npmjs.com/package/mcp-remote) bridge, which connects to `https://mcp.canva.com/mcp` and handles Canva's sign-in. No server of ours, no key, no account but your own.

## Install

Requirements: DeepSeek Harness 0.2.2 or newer and Node.js 18+ (`npx` on `PATH`).

```sh
dsh plugin add github:lumantir/pictor
```

Or, in the desktop app: **Plugins** > **Add plugin**, and enter the repository.

On first start a browser window opens for the Canva sign-in. The token is stored by `mcp-remote` in `~/.mcp-auth`; delete that folder to sign in with another account. The tools appear as `mcp__canva__*`.

## Use

Ask in plain language:

- "Create a vertical Instagram post announcing my talk on Saturday at 5 pm."
- "Make a 10-slide presentation about our quarterly results, with a dark theme."
- "Generate an image of a botanical line illustration on a navy background."
- "Replace the footer text of my latest design, show me the result, and export it as PNG."
- "Resize my poster to a square Instagram post and put the copy in a new folder called Campaign."
- "Search my designs for the 2026 report and summarise what is on each page."

## What it can do

| | What the agent does |
|---|---|
| **Create** | New designs and images from a written brief: posts, presentations, documents, posters, flyers, resumes |
| **Edit** | Text, images, shapes and pages of an existing design, through a draft with a preview |
| **Resize and reuse** | Copies, resized versions, merged pages, brand templates and autofill |
| **Organise** | Search designs, browse and create folders, move items |
| **Review** | Read comments, reply and add notes on a design |
| **Export** | PNG, JPG, PDF, PPTX, MP4, as a file you can download |

What it can use depends on your Canva plan and on what Canva's server offers today; the tool list comes from Canva, not from Pictor.

## Data and limits

- Everything goes through Canva's own MCP server, under your Canva account and its permissions. Nothing passes through a third-party service other than Canva and the npm registry (to fetch `mcp-remote`).
- The connected account is whichever account you approve in the browser. There is no credential in this repository.
- **The approval rule is not enforced by Pictor.** It comes from Canva's own tool instructions, which the agent follows: edits are drafts, and saving waits for your yes. Pictor adds no code that could stop an agent that ignores them. If you need a hard barrier, run the agent with permissions you are comfortable with and keep the Canva account for it separate.
- A new design is created without asking, because it leaves your existing work untouched. Deleting pages is permanent and needs your explicit approval.
- Background removal and some features depend on your Canva plan.
- It was tested on Windows with DeepSeek Harness 0.2.2-rc.5 and Node 24: connection, creating designs, generating an image, editing, and exporting PNG. Other platforms are untested.
- "Canva" is a trademark of Canva Pty Ltd. This project is not affiliated with or endorsed by Canva. Canva's [developer terms](https://www.canva.dev/docs/apps/mcp/prohibited-use/) apply to your use of its MCP server.

## The family

Pictor is a separate tool from Lumantir, and depends on none of the others. Lumantir's open projects on who controls an institution's AI are
[VelumOS](https://github.com/lumantir/velumos), [Dominium](https://github.com/lumantir/dominium),
[Capistrum](https://github.com/lumantir/capistrum), [Probum](https://github.com/lumantir/probum),
[Archivum](https://github.com/lumantir/archivum) and [Tutela](https://github.com/lumantir/tutela).

## Support

Pictor is open and has nothing to run on a Lumantir server. If it is useful to you, you can support the work at https://lumantir.com/en/donate/

## License

MIT. See [LICENSE](LICENSE).

---

<p align="center">
<a href="https://lumantir.com">lumantir.com</a> · <a href="https://github.com/lumantir">github.com/lumantir</a> · <a href="mailto:contact@lumantir.com">contact@lumantir.com</a>
</p>
