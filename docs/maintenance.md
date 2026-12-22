# Maintenance

## Update upstream content

1. Run `python scripts/sync_upstream.py --update`.
2. Review the diff. Read new scripts and new instructions before you accept them.
3. Check that the license of each source has not changed.
4. Update the commit links in `skills/universal-skill/NOTICE.md`.
5. Check the router for new references to missing skills.
6. Raise the version and add a `CHANGELOG.md` entry.
7. Run validation and tests.

If a fetch, path check or patch fails, the sync stops and changes nothing. Fix the cause and run it again.

The Vercel license file is maintained by hand, because the upstream repository has no license file. After you edit it, run `python scripts/sync_upstream.py --record`.

The sync and test scripts need Python 3.9 or later.

## Release

1. Set the same version in `SKILL.md`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` and `CHANGELOG.md`.
2. Merge into `main`.
3. Push a tag such as `v1.0.0`, or create a release on GitHub with that new tag. The release workflow builds and attaches the zip file.

## Roll back

- Repository. Revert the merge commit and release a new patch version.
- Installed copies. Check out the previous tag and run the installer again.
- Claude upload. Upload the zip file from the previous release.

## Add a module

1. Confirm the license allows redistribution.
2. Add an entry to `sources.lock.json` and run `python scripts/sync_upstream.py`.
3. Add the module to the router table, the routing order, the description and `NOTICE.md`.
4. Add test prompts to `evals/routing.json`.

## Checks

```bash
python scripts/validate.py
```

```bash
python -m unittest discover -s tests
```

```bash
claude plugin validate .
```

## Troubleshooting

| Symptom | Action |
|---|---|
| The agent does not use the skill | Name it in the request, then check the install path in [installation](installation.md) |
| Two skills answer the same request | Turn off the separately installed copies of the seven skills |
| Upload is rejected | Run validation and rebuild the zip file |
| Checksum error | A vendored file changed by hand or by line ending conversion. Restore it with git |
