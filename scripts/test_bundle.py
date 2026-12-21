"""Check the actual package after copying to an unrelated workspace."""

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import install


class TestBundle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.work = Path(cls.tmp.name)
        cls.root = cls.work / "installed skills"
        cls.manifest = install.load_manifest()
        subprocess.run([sys.executable, "-S", "-X", "utf8", str(install.REPO / "scripts" / "install.py"),
                        "--dest", str(cls.root)], check=True, cwd=cls.work)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_stage_mapping_matches_installed_skills_and_cli(self):
        entry = self.manifest["entrySkill"]
        cli = self.root / entry / "scripts" / "research_state.py"
        spec = importlib.util.spec_from_file_location("ledger", cli)
        ledger = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ledger)
        for record in self.manifest["skills"]:
            with self.subTest(skill=record["name"]):
                if record["name"] == entry:
                    self.assertEqual(record["stages"], ledger.STAGES)
                    continue
                text = (self.root / record["name"] / "SKILL.md").read_text(encoding="utf-8")
                meta = text.split("---", 2)[1]
                line = next(line for line in meta.splitlines() if line.strip().startswith("pipeline_stages:"))
                stages = [s.strip() for s in line.split(":", 1)[1].split(",")]
                self.assertEqual(record["stages"], stages)

    def test_local_links_and_exemplars_ship_with_each_skill(self):
        for folder in self.root.iterdir():
            docs = [folder / "SKILL.md", *(folder / "references").glob("*.md")]
            for doc in docs:
                for ref in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", doc.read_text(encoding="utf-8")):
                    if "://" in ref:
                        continue
                    path = (doc.parent / ref).resolve()
                    self.assertTrue(path.is_relative_to(folder) and path.is_file(), (doc, ref))
        cards = self.root / "research-writing" / "assets" / "exemplar-cards"
        names = set(re.findall(r"`([\w-]+\.md)`", (cards / "index.md").read_text(encoding="utf-8")))
        self.assertEqual(names, {p.name for p in cards.glob("*.md")} - {"index.md"})

    def execute(self, script, *args):
        proc = subprocess.run([sys.executable, "-S", "-X", "utf8", str(self.root / script), *args],
                              capture_output=True, encoding="utf-8", cwd=self.work)
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        return proc.stdout

    def test_working_directory_and_offline_helpers(self):
        state = "research-pipeline/scripts/research_state.py"
        self.execute(state, "init", "研究 项目", "--question", "改动是否降低误差？")
        result = json.loads(self.execute(state, "show", "研究 项目", "--json"))
        self.assertEqual(result["question"]["text"], "改动是否降低误差？")
        self.assertTrue((self.work / "研究 项目" / "STATE.md").is_file())
        self.assertFalse((self.root / "research-pipeline" / "研究 项目").exists())

        (self.work / "paper.md").write_text("该结果有局限 [@local].", encoding="utf-8")
        (self.work / "refs.bib").write_text(
            "@article{local, title={Example}, author={Lee, T.}, journal={Example}, year={2024}}",
            encoding="utf-8")
        audit = self.execute("research-literature/scripts/audit_citation_support.py",
                             "paper.md", "refs.bib", "--format", "tsv")
        self.assertIn("该结果有局限", audit)
        self.assertIn("local", audit)
        prose = self.execute("research-writing/scripts/check_prose.py", "paper.md", "--format", "json")
        self.assertEqual(json.loads(prose)["counts"]["error"], 0)
        query = self.execute("research-search/scripts/paginate.py", "--api", "openalex",
                             "--query", "filter=publication_year:2024", "--dry-run")
        self.assertIn("publication_year", query)


if __name__ == "__main__":
    unittest.main()
