# Third-party notices

The router (`SKILL.md`) is original work under the Apache License 2.0. Each module under `modules/` comes from the project below and keeps its own license. Full license texts are in `licenses/`.

| Module | Source | Copyright | License | Commit |
|---|---|---|---|---|
| idea-refine | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/6d9652ef3c1d10676d2bd61284e66c86cd3c6b41/skills/idea-refine) | Addy Osmani | MIT | 6d9652ef3c1d |
| frontend-design | [anthropics/skills](https://github.com/anthropics/skills/tree/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/frontend-design) | Anthropic | Apache-2.0 | c82f95bc9d46 |
| seo-audit | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills/tree/52e78c716af775e50b80f72025413872aa0b09b5/skills/seo-audit) | Corey Haines | MIT | 52e78c716af7 |
| technical-writing | [riekelt/technical-writer](https://github.com/riekelt/technical-writer/tree/d6c17be81adad54ee9b0fc90af54e3817846011d/plugins/technical-writer/skills/technical-writing) | riekelt | MIT | d6c17be81ada |
| enhance-prompt | [google-labs-code/stitch-skills](https://github.com/google-labs-code/stitch-skills/tree/5f0a59a4b58fd4e1eac60b95447bfb8005412902/plugins/stitch-utilities/skills/enhance-prompt) | Google Labs | Apache-2.0 | 5f0a59a4b58f |
| react-best-practices | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills/tree/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/react-best-practices) | Vercel Engineering | MIT (declared, no LICENSE file) | 18e8440f8e9e |
| brainstorming | [obra/superpowers](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195/skills/brainstorming) | Jesse Vincent | MIT | 522986dabe61 |

## Changes made to upstream files

- Each module's `SKILL.md` is renamed to `GUIDE.md`, so the package has one skill entry file.
- `modules/brainstorming/scripts/server.cjs` is modified. The remote logo request to `primeradiant.com`, which reports usage, is off unless `SUPERPOWERS_ENABLE_TELEMETRY=1` is set.
- No other upstream file is changed.

Product names and trademarks belong to their owners. Their use here identifies the source of each module and implies no endorsement.
