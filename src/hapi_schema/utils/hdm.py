"""Build enums from Humanitarian Data Model (HDM) registry vocabularies.

Test hook only: set HDM_REGISTRY_PATH to a checkout of the registry's
`registry/vocabularies` folder. When unset, HAPI's hard-coded enums are used
and the HDM-only columns are not created.
"""

import json
import os
import subprocess
from enum import Enum as PythonEnum
from pathlib import Path
from typing import Optional, Type

HDM_REGISTRY_PATH = os.environ.get("HDM_REGISTRY_PATH")
HDM_ENABLED = bool(HDM_REGISTRY_PATH)

# Registry commit the mapping was written against (OCHA-DAP/humanitarian-data-model).
# Set HDM_REGISTRY_SHA to test against another commit.
HDM_PINNED_SHA = os.environ.get(
    "HDM_REGISTRY_SHA", "951dd7050cdac6edf6f4bd852d2c899eea7d061d"
)


def registry_commit(path: str) -> str:
    """HEAD commit of the git checkout containing `path`."""
    result = subprocess.run(
        ["git", "-C", path, "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def check_registry_pinned() -> None:
    """Raise if the registry checkout is not at the pinned commit.

    A different commit can change term codes, and with them the Postgres enum
    labels, so a database built from another commit would not match.
    """
    if not HDM_ENABLED:
        return
    try:
        commit = registry_commit(HDM_REGISTRY_PATH)
    except (OSError, subprocess.CalledProcessError) as e:
        raise RuntimeError(
            f"HDM_REGISTRY_PATH {HDM_REGISTRY_PATH} is not a git checkout, "
            f"so its commit cannot be checked against {HDM_PINNED_SHA}"
        ) from e
    if commit != HDM_PINNED_SHA:
        raise RuntimeError(
            f"HDM registry at {HDM_REGISTRY_PATH} is at {commit}, "
            f"expected {HDM_PINNED_SHA}. Check out the pinned commit, "
            "or set HDM_REGISTRY_SHA to use this one."
        )


check_registry_pinned()


def hdm_terms(vocabulary: str) -> list[str]:
    path = Path(HDM_REGISTRY_PATH) / f"{vocabulary}.json"
    with open(path, encoding="utf-8") as f:
        return [term["const"] for term in json.load(f)["oneOf"]]


def build_hdm_enum(name: str, vocabulary: str) -> Optional[Type[PythonEnum]]:
    """Enum whose member names and values are the vocabulary's `const`s."""
    if not HDM_ENABLED:
        return None
    terms = hdm_terms(vocabulary)
    return PythonEnum(name, {t: t for t in terms}, type=str)
