# Installation

Tool behavior was checked against each vendor's official documentation on 2026-12-22. Vendors change paths often. Confirm in the vendor documentation if a tool does not find the skill.

## Installer

Run from a clone of this repository. Python 3.9 or later is required.

```bash
python scripts/install.py
```

```bash
python scripts/install.py --scope project --project ../my-app --agents-md
```

| Option | Effect |
|---|---|
| `--target` | `claude`, `agents`, `kiro`, `continue` or `all`. Repeatable. Default is `claude` and `agents` |
| `--scope` | `user` (default) or `project` |
| `--project` | Project folder for project scope |
| `--agents-md` | Adds a short pointer block to the project's `AGENTS.md` |
| `--link` | Creates a symlink instead of a copy. Needs symlink permission on Windows |
| `--force` | Backs up an existing folder into `skills-backup` and replaces it |
| `--uninstall` | Removes only what the installer created |
| `--dry-run` | Shows the actions without changes |

To update, pull the repository and run the installer again. If you changed an installed copy, the installer backs it up before it replaces it.

The installer refuses a project install into this repository, because the repository already loads the skill through links in `.claude/skills/` and `.agents/skills/`. On Windows those links need Developer Mode and `git config core.symlinks true` before cloning. Without them, use a user install.

## Per tool

| Tool | Where the skill goes | Simplest method |
|---|---|---|
| Claude Code | `.claude/skills/` or `~/.claude/skills/` | Plugin marketplace, or `--target claude` |
| Claude web and desktop | Uploaded to your account | Upload `universal-skill.zip`. See the README for menu names |
| ChatGPT | Uploaded to your workspace | Upload `universal-skill.zip`. Skills depend on plan and workspace settings |
| OpenAI Codex | `.agents/skills/` or `~/.agents/skills/` | Installer. See the Codex note |
| GitHub Copilot | `.agents/skills/`, `.github/skills/` or `~/.agents/skills/` | Installer, or `gh skill install jomardyan/AI-Skills universal-skill` |
| Cursor | `.agents/skills/` or `~/.agents/skills/` | Installer |
| Gemini CLI | `.agents/skills/` or `~/.agents/skills/` | Installer. See the Gemini CLI note |
| Google Antigravity | `.agents/skills/`. App and CLI also read `~/.agents/skills/` | Installer. See the Antigravity note |
| Devin Desktop (formerly Windsurf) | `.agents/skills/` or `~/.agents/skills/` | Installer |
| JetBrains Junie | `.agents/skills/` or `~/.agents/skills/` | Installer. The project must be trusted |
| Cline | `.agents/skills/` or `~/.agents/skills/` | Installer. A user-level skill wins over a project skill |
| OpenCode, Amp | `.agents/skills/` or `~/.agents/skills/` | Installer |
| Zed | `.agents/skills/` or `~/.agents/skills/` | Installer. Project skills load in trusted worktrees only |
| Kiro | `.kiro/skills/`, or `.agents/skills/` in the CLI 3.7.1 and later | `--target kiro` for the IDE |
| Continue | `.continue/skills/` | `--target continue`. The project is no longer maintained |
| Aider | No skill support | See the Aider note |

Many tools also install from GitHub with the third-party `skills` command.

```bash
npx skills add jomardyan/AI-Skills
```

## Notes

### Codex

The documentation for Codex CLI 0.176.0 and later says the first skill list holds names only. Automatic selection can then miss the skill. Use one of these.

- Name it in the request with `$universal-skill`.
- Add the pointer block with `--agents-md`.
- Set `omit_skill_descriptions = false` under `[features]` in `~/.codex/config.toml`.

### Gemini CLI

Since 2026-06-18 Gemini CLI no longer serves free, Google AI Pro or Ultra accounts. Those users moved to Antigravity. Code Assist Standard and Enterprise and paid API keys still work.

You can also use the built-in command. It installs into `~/.gemini/skills/`, so do not combine it with the installer. Remove that copy with `gemini skills uninstall universal-skill`.

```bash
gemini skills install https://github.com/jomardyan/AI-Skills --path skills/universal-skill
```

### Antigravity

The Antigravity IDE does not read `~/.agents/skills/`. Use a project install, or copy the skill folder to `~/.gemini/config/skills/`.

Skills uploaded for Remote Agents are limited to 100 files and 2 MiB. This skill has more files. Commit it to `.agents/skills/` in the repository instead.

### Aider

Aider does not load skills on demand. Load the router and the module you need.

```bash
aider --read skills/universal-skill/SKILL.md --read skills/universal-skill/modules/technical-writing/GUIDE.md
```

### Chat tools without skill support

Attach `SKILL.md` and the module's `GUIDE.md` to the conversation and ask the assistant to follow them.

## Check the installation

Ask your agent which skills are available. Then send a test request such as "Audit the SEO of this page". The agent should read the router and then `modules/seo-audit/GUIDE.md`.

## Remove

Remove user installs for every target.

```bash
python scripts/install.py --uninstall --target all
```

Remove a project install.

```bash
python scripts/install.py --uninstall --target all --scope project --project ../my-app
```

Remove copies made by `gemini`, `gh` or `npx` with the same tool.

For the Claude Code plugin, run the command below.

```bash
claude plugin uninstall universal-skill@ai-skills
```
