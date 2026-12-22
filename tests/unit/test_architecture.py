"""Rules about which package may import which."""

import ast
from pathlib import Path

import pytest

SRC = Path("src/contract_intel")


def imported_packages(path: Path) -> set[str]:
    """Names of the contract_intel packages that a module imports, at any depth in the file."""
    names = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names += [f"{node.module}.{a.name}" for a in node.names]
    return {n.split(".")[1] for n in names if n.startswith("contract_intel.")}


def importers_of(package: str, outside: set[str]) -> list[str]:
    return [
        str(p.relative_to(SRC))
        for p in sorted(SRC.rglob("*.py"))
        if p.relative_to(SRC).parts[0] not in outside and package in imported_packages(p)
    ]


def test_production_code_never_imports_the_evaluation_package() -> None:
    assert importers_of("evaluation", outside={"evaluation"}) == []


def test_only_entry_points_import_the_api() -> None:
    assert importers_of("api", outside={"api"}) == []


@pytest.mark.parametrize("leaf", ["domain", "providers"])
def test_leaf_packages_import_nothing_above_them(leaf: str) -> None:
    found = {name for p in (SRC / leaf).rglob("*.py") for name in imported_packages(p)}
    assert found <= {leaf, "domain"}
