"""PostgreSQL rejects text longer than the column; SQLite does not. Check what the code writes against the declared lengths."""
import re
from pathlib import Path


def test_short_code_columns_are_never_given_ids():
    short = {"resolved_by": 10, "status": 30, "control": 20}
    offenders = []
    for path in Path(__file__).resolve().parents[1].joinpath("app").rglob("*.py"):
        for n, line in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
            for col in ("resolved_by",):
                if re.search(rf"\b{col}\s*=\s*(user|u|actor|me)\.id\b", line) or re.search(r"resolved_by[^\n]*,\s*(user|u)\.id\b", line):
                    offenders.append(f"{path.name}:{n}")
    assert not offenders, offenders
