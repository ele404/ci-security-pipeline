"""
Test dei workflow riutilizzabili: le versioni sono fissate, e il controllo delle dipendenze dice
chiaramente quando NON e' avvenuto. Lo script viene preso dal YAML ed eseguito con un pip-audit
finto: niente rete.
"""

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
EXAMPLES = sorted((ROOT / "examples").glob("caller-*.yml"))


class DependencyAuditTests(unittest.TestCase):
    def setUp(self):
        workflow = yaml.safe_load((ROOT / ".github/workflows/python-ci.yml").read_text("utf-8"))
        self.script, = [s["run"] for s in workflow["jobs"]["audit"]["steps"] if "pip-audit -r" in s.get("run", "")]
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tmp = Path(temporary.name)
        fake = self.tmp / "bin" / "pip-audit"
        fake.parent.mkdir()
        fake.write_text('#!/bin/sh\necho "AUDIT $*"\nexit "${FAKE_EXIT:-0}"\n')
        fake.chmod(0o755)

    def run_step(self, files, required="false", audit_exit="0"):
        project = Path(tempfile.mkdtemp(dir=self.tmp))
        for name, text in files.items():
            (project / name).write_text(text)
        env = dict(os.environ, PATH=f"{self.tmp / 'bin'}:{os.environ['PATH']}", REQUIRED=required,
                   FAKE_EXIT=audit_exit, GITHUB_STEP_SUMMARY=str(project / "summary"))
        done = subprocess.run(["bash", "-e", "-c", self.script], cwd=project, env=env, capture_output=True, text=True)
        return done.returncode, done.stdout

    def test_supported_manifests(self):
        self.assertEqual(self.run_step({"requirements.txt": "x"}), (0, "AUDIT -r requirements.txt\n"))
        self.assertEqual(self.run_step({"pyproject.toml": "[project]\nname='x'"}), (0, "AUDIT .\n"))

    def test_a_vulnerability_fails_the_job(self):
        self.assertEqual(self.run_step({"requirements.txt": "x"}, audit_exit="1")[0], 1)
        self.assertEqual(self.run_step({"pyproject.toml": "[project]"}, audit_exit="1")[0], 1)

    def test_unsupported_manifest_is_never_silent(self):
        for files in ({}, {"poetry.lock": ""}, {"pyproject.toml": "[tool.ruff]"}):
            with self.subTest(files=files):
                code, out = self.run_step(files)
                self.assertEqual(code, 0)
                self.assertIn("::warning::Dependency audit NOT RUN", out)
                code, out = self.run_step(files, required="true")
                self.assertEqual(code, 1)
                self.assertIn("::error::Dependency audit NOT RUN", out)


class PolicyTests(unittest.TestCase):
    """Il repo consiglia di fissare tutto: deve farlo per primo."""

    def test_actions_are_pinned_to_a_commit(self):
        for path in WORKFLOWS + EXAMPLES:
            for line in re.findall(r"uses:\s*(.+)", path.read_text("utf-8")):
                if line.startswith("ele404/ci-security-pipeline/"):
                    continue        # i workflow di questo stesso repo, vedi README
                with self.subTest(file=path.name, uses=line):
                    self.assertRegex(line, r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}\s+# v\d+\.\d+\.\d+$")

    def test_tools_have_an_exact_version(self):
        for path in WORKFLOWS:
            for line in re.findall(r"- run: pip install (.+)", path.read_text("utf-8")):
                with self.subTest(file=path.name, install=line):
                    self.assertRegex(line, r"^([\w-]+==\d+(\.\d+)+|-r \.github/requirements-ci\.txt)$")

    def test_no_workflow_can_write_by_default(self):
        for path in WORKFLOWS + EXAMPLES:
            with self.subTest(file=path.name):
                self.assertEqual(yaml.safe_load(path.read_text("utf-8"))["permissions"], {"contents": "read"})


class DependencyInstallTests(unittest.TestCase):
    """PIPE-01: il passo di installazione deve installare anche da un pyproject con [project],
    non solo da requirements.txt, altrimenti i test di un consumatore 'solo pyproject' girano
    senza dipendenze."""

    def setUp(self):
        workflow = yaml.safe_load((ROOT / ".github/workflows/python-ci.yml").read_text("utf-8"))
        self.script, = [s["run"] for s in workflow["jobs"]["test"]["steps"]
                        if s.get("name") == "Install dependencies"]
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tmp = Path(temporary.name)
        fake = self.tmp / "bin" / "pip"
        fake.parent.mkdir()
        fake.write_text('#!/bin/sh\necho "PIP $*"\n')
        fake.chmod(0o755)

    def run_step(self, files):
        project = Path(tempfile.mkdtemp(dir=self.tmp))
        for name, text in files.items():
            (project / name).write_text(text)
        env = dict(os.environ, PATH=f"{self.tmp / 'bin'}:{os.environ['PATH']}",
                   GITHUB_STEP_SUMMARY=str(project / "summary"))
        done = subprocess.run(["bash", "-e", "-c", self.script], cwd=project, env=env,
                              capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr

    def test_requirements_txt_is_installed(self):
        code, out = self.run_step({"requirements.txt": "requests==2.32.3\n"})
        self.assertEqual(code, 0)
        self.assertIn("PIP install -r requirements.txt", out)
        self.assertNotIn("PIP install .", out)

    def test_pyproject_only_is_installed(self):
        code, out = self.run_step({"pyproject.toml": "[project]\nname = 'x'\nversion = '0'\n"})
        self.assertEqual(code, 0)
        self.assertIn("PIP install .", out)

    def test_neither_warns_without_failing(self):
        code, out = self.run_step({"README.md": "x\n"})
        self.assertEqual(code, 0)
        self.assertIn("installed no project dependencies", out)


if __name__ == "__main__":
    unittest.main()
