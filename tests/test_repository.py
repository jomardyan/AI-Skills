"""Tests for validation, packaging and installation. Run with python -m unittest discover -s tests"""

import contextlib
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build  # noqa: E402
import install  # noqa: E402
import sync_upstream  # noqa: E402
import validate  # noqa: E402


def quiet(function, *args):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return function(*args)


class RepositoryTests(unittest.TestCase):
    def test_validation_passes(self):
        self.assertEqual(quiet(validate.main), 0)

    def test_telemetry_patch_is_applied(self):
        server = ROOT / "skills/universal-skill/modules/brainstorming/scripts/server.cjs"
        self.assertIn("SUPERPOWERS_ENABLE_TELEMETRY", server.read_text(encoding="utf-8"))

    def test_checksum_detects_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "a.md").write_text("one", encoding="utf-8")
            before = sync_upstream.tree_hash(folder)
            (folder / "a.md").write_text("two", encoding="utf-8")
            self.assertNotEqual(before, sync_upstream.tree_hash(folder))


class SyncSafetyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.repo = self.base / "repo"
        (self.repo / "skill").mkdir(parents=True)
        (self.repo / "skill" / "SKILL.md").write_text("x", encoding="utf-8")
        (self.base / "secret").write_text("secret", encoding="utf-8")

    def link(self, path, target, folder=False):
        try:
            path.symlink_to(target, target_is_directory=folder)
        except OSError:
            self.skipTest("Symlinks are not available")

    def stage(self, **changes):
        source = {"module": "m", "repo": "o/r", "path": "skill", "license_file": "LICENSE", **changes}
        sync_upstream.stage(source, self.repo, self.base / "staging")

    def test_linked_license_is_refused(self):
        self.link(self.repo / "LICENSE", self.base / "secret")
        with self.assertRaises(sync_upstream.SyncError):
            self.stage()

    def test_linked_skill_folder_is_refused(self):
        self.link(self.repo / "linked", self.repo / "skill", folder=True)
        with self.assertRaises(sync_upstream.SyncError):
            self.stage(path="linked", license_file=None)

    def test_path_outside_the_checkout_is_refused(self):
        with self.assertRaises(sync_upstream.SyncError):
            self.stage(license_file="../secret")


class PublishTests(unittest.TestCase):
    def test_failed_publish_restores_every_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill, staging = Path(tmp) / "skill", Path(tmp) / "staging"
            for name in ("a", "b"):
                for root, text in ((skill, "old"), (staging, "new")):
                    (root / "modules" / name).mkdir(parents=True)
                    (root / "modules" / name / "GUIDE.md").write_text(text, encoding="utf-8")
            real = sync_upstream.os.rename

            def failing(source, target):
                if Path(source).name == "new-1":
                    raise OSError("locked")
                real(source, target)

            with mock.patch.object(sync_upstream, "SKILL_DIR", skill), mock.patch.object(sync_upstream.os, "rename", failing):
                with self.assertRaises(OSError):
                    sync_upstream.publish([{"module": "a"}, {"module": "b"}], staging)
            for name in ("a", "b"):
                self.assertEqual((skill / "modules" / name / "GUIDE.md").read_text(encoding="utf-8"), "old")
            self.assertEqual(sorted(p.name for p in skill.iterdir()), ["licenses", "modules"])


class WorkflowTests(unittest.TestCase):
    def test_workflows_parse(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML is not installed")
        for path in (ROOT / ".github" / "workflows").glob("*.yml"):
            yaml.safe_load(path.read_text(encoding="utf-8"))


class BuildTests(unittest.TestCase):
    def test_archive_layout_and_reproducibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = build.build(Path(tmp) / "a.zip")
            second = build.build(Path(tmp) / "b.zip")
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with zipfile.ZipFile(first) as archive:
                names = archive.namelist()
        self.assertTrue(all(name.startswith("universal-skill/") for name in names))
        self.assertEqual([n for n in names if n.lower().endswith("/skill.md")], ["universal-skill/SKILL.md"])
        self.assertIn("universal-skill/NOTICE.md", names)


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name).resolve()
        patcher = mock.patch.object(Path, "home", return_value=self.home)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_install(self, *args):
        return quiet(install.main, list(args))

    def skill(self, folder):
        return self.home / folder / "skills" / "universal-skill"

    def test_install_update_and_uninstall(self):
        self.assertEqual(self.run_install(), 0)
        self.assertEqual(self.run_install(), 0)
        for folder in (".claude", ".agents"):
            self.assertTrue((self.skill(folder) / "SKILL.md").is_file())
        self.assertEqual(self.run_install("--uninstall"), 0)
        self.assertFalse(self.skill(".claude").exists())

    def test_repository_links_are_never_touched(self):
        for extra in ((), ("--uninstall",), ("--force",)):
            with self.assertRaises(SystemExit):
                self.run_install("--scope", "project", "--project", str(ROOT), *extra)
        self.assertTrue((ROOT / "skills/universal-skill/SKILL.md").is_file())

    def test_dry_run_changes_nothing(self):
        self.assertEqual(self.run_install("--dry-run"), 0)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_foreign_folder_is_protected_then_backed_up(self):
        foreign = self.skill(".claude")
        foreign.mkdir(parents=True)
        (foreign / "SKILL.md").write_text("mine", encoding="utf-8")
        self.assertEqual(self.run_install("--target", "claude"), 1)
        self.assertEqual(self.run_install("--target", "claude", "--uninstall"), 0)
        self.assertEqual((foreign / "SKILL.md").read_text(encoding="utf-8"), "mine")
        self.assertEqual(self.run_install("--target", "claude", "--force"), 0)
        saved = list((self.home / ".claude" / "skills-backup").glob("universal-skill-*/SKILL.md"))
        self.assertEqual([p.read_text(encoding="utf-8") for p in saved], ["mine"])

    def project(self, content=None):
        project = self.home / "app"
        project.mkdir()
        if content is not None:
            (project / "AGENTS.md").write_bytes(content)
        return project, ("--scope", "project", "--project", str(project))

    def test_marker_mentioned_in_prose_keeps_user_text(self):
        original = b"Do not edit `<!-- universal-skill:begin -->` blocks.\nKEEP ME\n"
        project, args = self.project(original)
        self.assertEqual(self.run_install(*args, "--agents-md"), 0)
        self.assertEqual(self.run_install(*args, "--uninstall"), 0)
        self.assertEqual((project / "AGENTS.md").read_bytes(), original)

    def test_damaged_or_unreadable_agents_md_stops_before_any_change(self):
        for content in (b"<!-- universal-skill:begin -->\nKEEP\n", "za\u017c\u00f3\u0142\u0107".encode("cp1250")):
            project, args = self.project(content)
            self.assertEqual(self.run_install(*args, "--agents-md"), 1)
            self.assertEqual((project / "AGENTS.md").read_bytes(), content)
            self.assertEqual([p.name for p in project.iterdir()], ["AGENTS.md"])
            (project / "AGENTS.md").unlink()
            project.rmdir()

    def test_block_stays_while_its_copy_stays(self):
        project, args = self.project()
        self.assertEqual(self.run_install(*args, "--agents-md"), 0)
        self.assertEqual(self.run_install(*args, "--uninstall", "--target", "claude"), 0)
        self.assertTrue((project / "AGENTS.md").is_file())
        self.assertEqual(self.run_install(*args, "--uninstall"), 0)
        self.assertFalse((project / "AGENTS.md").exists())

    def test_user_changes_are_backed_up(self):
        self.assertEqual(self.run_install("--target", "claude"), 0)
        for extra in ((), ("--uninstall",)):
            if not self.skill(".claude").exists():
                self.assertEqual(self.run_install("--target", "claude"), 0)
            (self.skill(".claude") / "NOTES.md").write_text("mine", encoding="utf-8")
            self.assertEqual(self.run_install("--target", "claude", *extra), 0)
        backups = self.home / ".claude" / "skills-backup"
        self.assertTrue(list(backups.glob("*/NOTES.md")))

    def test_failed_copy_leaves_no_partial_install(self):
        with mock.patch.object(install.shutil, "copytree", side_effect=OSError("disk full")):
            self.assertEqual(self.run_install("--target", "claude"), 1)
        self.assertFalse(self.skill(".claude").exists())
        self.assertEqual(self.run_install("--target", "claude"), 0)

    def test_failed_swap_restores_the_previous_install(self):
        self.assertEqual(self.run_install("--target", "claude"), 0)
        with mock.patch.object(install.os, "replace", side_effect=OSError("cross-device link")):
            self.assertEqual(self.run_install("--target", "claude"), 1)
        self.assertTrue((self.skill(".claude") / "SKILL.md").is_file())
        self.assertEqual([p.name for p in self.skill(".claude").parent.iterdir()], ["universal-skill"])

    def test_dangling_link_counts_as_a_change(self):
        self.assertEqual(self.run_install("--target", "claude"), 0)
        try:
            (self.skill(".claude") / "mylink").symlink_to(self.home / "missing")
        except OSError:
            self.skipTest("Symlinks are not available")
        self.assertEqual(self.run_install("--target", "claude"), 0)
        self.assertEqual([p.name for p in self.skill(".claude").parent.iterdir()], ["universal-skill"])
        saved = (self.home / ".claude" / "skills-backup").glob("*/*")
        self.assertTrue(any(path.name == "mylink" and path.is_symlink() for path in saved))

    def test_unreadable_agents_md_does_not_block_uninstall(self):
        project, args = self.project()
        self.assertEqual(self.run_install(*args), 0)
        (project / "AGENTS.md").write_bytes(b"\xff\xfe bad")
        self.assertEqual(self.run_install(*args, "--uninstall"), 0)
        self.assertFalse((project / ".claude/skills/universal-skill").exists())
        self.assertEqual((project / "AGENTS.md").read_bytes(), b"\xff\xfe bad")

    def test_byte_order_mark_is_accepted_and_kept(self):
        project, args = self.project()
        self.assertEqual(self.run_install(*args, "--agents-md"), 0)
        agents = project / "AGENTS.md"
        agents.write_bytes(b"\xef\xbb\xbf" + agents.read_bytes() + b"mine\n")
        self.assertEqual(self.run_install(*args, "--agents-md"), 0)
        self.assertEqual(self.run_install(*args, "--uninstall"), 0)
        self.assertEqual(agents.read_bytes(), b"\xef\xbb\xbfmine\n")

    def test_agents_md_block_is_idempotent_and_removable(self):
        project = self.home / "app"
        project.mkdir()
        (project / "AGENTS.md").write_bytes(b"# Rules\r\n\r\nKeep tests green.\r\n")
        args = ("--scope", "project", "--project", str(project), "--agents-md")
        self.assertEqual(self.run_install(*args), 0)
        first = (project / "AGENTS.md").read_bytes()
        self.assertEqual(self.run_install(*args), 0)
        self.assertEqual((project / "AGENTS.md").read_bytes(), first)
        self.assertIn(b".agents/skills/universal-skill/SKILL.md", first)
        self.assertEqual(self.run_install("--scope", "project", "--project", str(project), "--uninstall"), 0)
        self.assertEqual((project / "AGENTS.md").read_bytes(), b"# Rules\r\n\r\nKeep tests green.\r\n")


if __name__ == "__main__":
    unittest.main()
