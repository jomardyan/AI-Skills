# Security

## Report a problem

Use GitHub private vulnerability reporting on this repository (Security tab). Do not open a public issue for an unfixed vulnerability. For a defect in upstream code, also report it to the source project listed in [the notice file](skills/universal-skill/NOTICE.md).

## What the skill can run

| Script | Behavior |
|---|---|
| `modules/idea-refine/scripts/idea-refine.sh` | Creates `docs/ideas/` in the current folder |
| `modules/brainstorming/scripts/start-server.sh` | Starts a local Node.js web server in the background |
| `modules/brainstorming/scripts/stop-server.sh` | Stops that server |

## Known points for the visual companion

- It listens on `127.0.0.1` by default and requires a session key. Do not bind it to `0.0.0.0` on a shared network, because it uses plain HTTP.
- With `--project-dir` it stores files, including the key, in `.superpowers/`. Add that folder to `.gitignore`.
- Do not use `--project-dir` in an untrusted project that already contains `.superpowers/`. The upstream code does not check for symlinks there.
- The idle timeout is four hours. Stop the server when you finish.
- The stop script deletes session folders under `/tmp`, including mockups of a project that sits under `/tmp`.
- The upstream remote logo request is off unless `SUPERPOWERS_ENABLE_TELEMETRY=1` is set.

These points come from a static review of the pinned commit. No penetration test was run.

## Code examples

One React rule example passes a session cookie value to a logging function. Do not log session identifiers or tokens.
