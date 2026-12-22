# Architecture

## Goal

One installable skill that covers seven jobs, works in many agents, and can follow upstream updates without manual merging.

## Structure

```text
skills/universal-skill/
  SKILL.md            Router. Triggers, routing, precedence, guardrails, fallbacks
  NOTICE.md           Attribution and list of changes
  licenses/           One license file per module
  modules/<name>/     Upstream folder. SKILL.md renamed to GUIDE.md
```

## Load flow

1. The agent reads only the name and description at start.
2. A matching task loads the router.
3. The router selects a module and the agent reads its guide.
4. The guide pulls in reference files as needed.

This keeps context use low. The large React rule set loads one rule at a time.

## Decisions

| Decision | Reason | Cost |
|---|---|---|
| One router, not one merged document | Keeps context small and upstream text intact | The description has to carry all triggers |
| Rename upstream `SKILL.md` to `GUIDE.md` | Uploaders expect one skill entry file, and agents do not register modules twice | Module frontmatter no longer drives behavior |
| Conflicts resolved in the router | Upstream updates stay mechanical | The router must be reviewed after each update |
| Upstream pinned by commit and checksum | Reproducible builds and visible changes | Updates are a deliberate step |
| Copy by default in the installer | Works on Windows without extra permission | Run the installer again after updates |
| No runtime dependencies | Scripts use the Python standard library | The frontmatter parser supports a small YAML subset |

## Trust boundaries

- Upstream content is treated as data during sync. The sync script never executes it. It rejects symlinks and paths that leave the upstream checkout, including license paths.
- A patch fails when its target text changes, so a security patch cannot disappear silently.
- Modules are staged and checked before any file in the repository changes.
- Checksums cover module files and license files.
- The router tells agents not to edit agent configuration, commit, or download packages without approval. These are instructions to a model, not an enforced control. Use your agent's permission settings for enforcement.

## Limits

- Automatic module selection depends on the model. `evals/routing.json` holds test prompts.
- Modules refer to some skills that are not included. The router lists a fallback for each.
- The brainstorming visual companion needs Node.js and bash.
