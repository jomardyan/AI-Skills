# Agent instructions

This repository publishes `universal-skill`, one Agent Skill with seven modules.

## Using the skill here

Read `skills/universal-skill/SKILL.md` when a task matches its description.

## Changing the repository

- Edit the router in `skills/universal-skill/SKILL.md`.
- Do not edit files in `skills/universal-skill/modules/` by hand. They are upstream copies. Declare a patch in `sources.lock.json` and run `python scripts/sync_upstream.py`.
- Keep exactly one `SKILL.md` inside the skill folder.
- Run `python scripts/validate.py` and `python -m unittest discover -s tests` before you commit.
- Use the same version in `SKILL.md`, both files in `.claude-plugin/` and `CHANGELOG.md`.
- Use plain hyphens. Validation rejects em and en dashes in authored files.
