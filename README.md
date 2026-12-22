# AI-Skills

`universal-skill` is one [Agent Skill](https://agentskills.io/specification) that combines seven skills. A short router reads the task and loads only the module it needs.

## Modules

| Module | What it does |
|---|---|
| idea-refine | Turns a vague idea into a focused one-page concept |
| brainstorming | Agrees a design before anything gets built |
| frontend-design | Guides distinctive visual and UI design |
| react-best-practices | 70 React and Next.js performance rules |
| seo-audit | Technical, on-page, local and international SEO audits |
| technical-writing | Writes and reviews technical documents |
| enhance-prompt | Improves prompts for Stitch and other UI generators |

## Install

### Claude Code

```bash
claude plugin marketplace add jomardyan/AI-Skills
```

```bash
claude plugin install universal-skill@ai-skills
```

### Claude on the web and desktop

1. Download `universal-skill.zip` from the latest release, or build it with `python scripts/build.py`.
2. In Claude, open **Plugins**, select **Add**, then **Upload plugin**. In the older layout, open **Customize**, then **Skills**, and upload a skill.

Code execution must be enabled. On Team and Enterprise plans an owner controls this setting and skill uploads.

### Codex, Cursor, GitHub Copilot, Gemini CLI and other agents

```bash
git clone https://github.com/jomardyan/AI-Skills
```

```bash
python AI-Skills/scripts/install.py
```

The installer copies the skill to `~/.claude/skills` and `~/.agents/skills`. Use `python3` if `python` is not available. See [installation](docs/installation.md) for each tool, project installs and options.

## Use

Ask for the work in plain words. Examples are below.

- "Refine this idea for an internal reporting tool."
- "Audit why our product pages stopped ranking."
- "Review this React component for performance."
- "Write a runbook for the nightly data load."

You can also name a module, for example "use seo-audit".

If you already have any of the seven skills installed separately, turn them off. Otherwise two skills compete for the same requests.

## Repository layout

```text
skills/universal-skill/     The skill (router, modules, licenses)
.claude-plugin/             Claude Code plugin and marketplace manifests
.claude/ and .agents/       Links that load the skill inside this repository
scripts/                    install, build, validate, sync
adapters/                   Text that the installer adds to AGENTS.md
evals/                      Routing test prompts
tests/                      Automated tests
docs/                       Installation, architecture, maintenance
```

## Security

The skill contains instructions and a few scripts. Review them before use. The optional brainstorming visual companion starts a local web server. Its upstream usage tracking is off in this package. See [security](SECURITY.md).

## License

Original content is under the [Apache License 2.0](LICENSE). The modules come from other projects and keep their own MIT or Apache 2.0 licenses. See [third-party notices](THIRD_PARTY_NOTICES.md).

## More

- [Architecture](docs/architecture.md)
- [Maintenance](docs/maintenance.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
