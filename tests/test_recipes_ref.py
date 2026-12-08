from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from recipes_ref import LATEST_TAG, latest_release_tag, resolve_recipes_ref


def git(*args: str, cwd: Path) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class RecipesRefTests(unittest.TestCase):
    def test_latest_release_tag_compares_versions_numerically(self) -> None:
        tags = ["v0.1.9", "v0.1.10", "v0.2.0beta", "cosima_cookbook", "v0.1.2"]
        self.assertEqual(latest_release_tag(tags), "v0.1.10")

    def test_latest_release_tag_without_releases(self) -> None:
        self.assertIsNone(latest_release_tag(["cosima_cookbook"]))

    def test_other_refs_are_unchanged(self) -> None:
        def no_lookup(url: str) -> list[str]:
            raise AssertionError("tags should not be listed")

        for ref in ["main", "v0.1.8", "6278c5bf45924f756de9c00058eecdea0514d7ad"]:
            self.assertEqual(resolve_recipes_ref(ref, "unused", list_tags=no_lookup), ref)

    def test_latest_tag_without_releases_raises(self) -> None:
        with self.assertRaises(ValueError):
            resolve_recipes_ref(LATEST_TAG, "repo", list_tags=lambda url: ["cosima_cookbook"])

    def test_planners_resolve_latest_tag_from_repository(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "recipes"
            repo.mkdir()
            git("init", "-q", cwd=repo)
            git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "c",
                cwd=repo)
            for tag in ["v0.1.9", "v0.1.10", "cosima_cookbook"]:
                git("tag", tag, cwd=repo)

            for planner, config_flag, config, extra in [
                ("plan_cosima_all_recipes.py", "--config", "cosima-all-recipes.json", []),
                ("plan_cosima_smoke.py", "--manifest", "cosima-smoke.json",
                 ["--notebook-path", "02-Easy-Recipes/Barotropic_Streamfunction.ipynb"]),
            ]:
                with self.subTest(planner=planner):
                    data = json.loads((ROOT / ".github/configs" / config).read_text())
                    self.assertEqual(data["defaults"]["recipes_ref"], LATEST_TAG)
                    data["defaults"]["repository_url"] = str(repo)
                    config_path = Path(tmp) / config
                    config_path.write_text(json.dumps(data))
                    out = Path(tmp) / f"{planner}.json"
                    subprocess.run(
                        [sys.executable, str(ROOT / "scripts" / planner), config_flag, str(config_path),
                         "--out", str(out), *extra],
                        check=True, capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"},
                    )
                    self.assertEqual(json.loads(out.read_text())["recipes_ref"], "v0.1.10")


if __name__ == "__main__":
    unittest.main()
