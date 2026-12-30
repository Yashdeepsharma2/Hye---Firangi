"""Static Motor signature checks; not a MongoDB command or server integration test."""
import ast
import inspect
from pathlib import Path

from motor.motor_asyncio import AsyncIOMotorCollection

APP = Path(__file__).resolve().parents[1] / "app"
COLLECTION_METHODS = frozenset({
    "insert_one", "insert_many", "delete_one", "delete_many", "update_one", "update_many",
    "find_one", "find_one_and_update", "find_one_and_delete", "count_documents", "create_index",
})


def inspect_calls(source: str, filename: str) -> tuple[int, list[str]]:
    inspected = 0
    unsupported = []
    for node in ast.walk(ast.parse(source, filename=filename)):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        name = node.func.attr
        if name not in COLLECTION_METHODS:
            continue
        # Dynamic **kwargs and starred positional values cannot be fully checked
        # statically. Options accepted through **kwargs still need real DB tests.
        if any(isinstance(arg, ast.Starred) for arg in node.args):
            continue
        args = [object()] * (len(node.args) + 1)  # collection self
        kwargs = {keyword.arg: object() for keyword in node.keywords if keyword.arg is not None}
        try:
            inspect.signature(getattr(AsyncIOMotorCollection, name)).bind(*args, **kwargs)
        except TypeError as exc:
            unsupported.append(f"{filename}:{node.lineno} {name}: {exc}")
        inspected += 1
    return inspected, unsupported


def test_static_collection_call_shapes_match_installed_motor_signatures():
    inspected = 0
    unsupported = []
    for path in APP.rglob("*.py"):
        count, problems = inspect_calls(path.read_text(encoding="utf-8"), str(path.relative_to(APP)))
        inspected += count
        unsupported.extend(problems)
    assert inspected >= 50, "unexpectedly few collection calls inspected"
    assert not unsupported, "Unsupported installed Motor call shapes:\n" + "\n".join(unsupported)


def test_checker_detects_unsupported_update_one_keyword():
    inspected, problems = inspect_calls('async def f(c):\n    await c.update_one({}, {}, maxTimeMS=2000)', "fixture.py")
    assert inspected == 1 and len(problems) == 1
    assert "update_one" in problems[0] and "maxTimeMS" in problems[0]
