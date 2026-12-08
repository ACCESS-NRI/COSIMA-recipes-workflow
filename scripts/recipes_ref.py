"""Resolve the COSIMA Recipes ref that a run tests."""
from __future__ import annotations

import re
import subprocess
from collections.abc import Callable, Iterable

# Special value of `recipes_ref`: the newest release tag (vX.Y.Z) of COSIMA Recipes.
LATEST_TAG = "latest-tag"
RELEASE_TAG = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")


def list_remote_tags(repository_url: str) -> list[str]:
    """Return the names of the tags in the remote repository."""
    output = subprocess.run(
        ["git", "ls-remote", "--tags", "--refs", repository_url],
        check=True, capture_output=True, text=True, timeout=120,
    ).stdout
    return [line.split("refs/tags/", 1)[1] for line in output.splitlines() if "refs/tags/" in line]


def latest_release_tag(tags: Iterable[str]) -> str | None:
    """Return the newest vX.Y.Z tag, comparing versions numerically (v0.1.10 is newer than v0.1.9)."""
    releases = [tag for tag in tags if RELEASE_TAG.match(tag)]
    if not releases:
        return None
    return max(releases, key=lambda tag: tuple(int(part) for part in RELEASE_TAG.match(tag).groups()))


def resolve_recipes_ref(
    recipes_ref: str,
    repository_url: str,
    list_tags: Callable[[str], list[str]] = list_remote_tags,
) -> str:
    """Return `recipes_ref`, or the newest release tag if `recipes_ref` is `latest-tag`."""
    if recipes_ref != LATEST_TAG:
        return recipes_ref
    tag = latest_release_tag(list_tags(repository_url))
    if tag is None:
        raise ValueError(f"no release tags (vX.Y.Z) found in {repository_url}")
    return tag
