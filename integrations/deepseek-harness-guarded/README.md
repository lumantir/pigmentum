# Pigmentum guard for DeepSeek Harness

1. `pip install pigmentum`, then `pigmentum init` and edit `~/.pigmentum/rules.toml`.
2. In DeepSeek Harness: **Plugins** > **Add plugin**, and choose this folder.
3. On the first Canva action a browser window opens for the Canva sign-in.

The Canva tools appear as `mcp__canva__*`, always through Pigmentum. Do not enable the plain Pigmentum bundle at the
same time: both use the server name `canva`.