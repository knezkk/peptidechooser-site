#!/usr/bin/env python3
"""A slow moment of the database must not stop the daily publish: pull_data.fetch asks again, then gives up loudly."""
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pull_data  # noqa: E402


class QueryCanceled(Exception):
    pass


class SyntaxProblem(Exception):
    pass


def run(outcomes):
    """fetch() against a fake database that answers with these outcomes in order; returns (result, waits, calls)."""
    left, waits, calls = list(outcomes), [], []

    class Fake:
        description = [types.SimpleNamespace(name="n")]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def cursor(self):
            return self

        def execute(self, sql):
            calls.append(sql)
            out = left.pop(0)
            if isinstance(out, Exception):
                raise out
            self.rows = out

        def fetchall(self):
            return self.rows

    sys.modules["psycopg"] = types.SimpleNamespace(
        connect=lambda *a, **k: Fake(), errors=types.SimpleNamespace(QueryCanceled=QueryCanceled))
    pull_data.time = types.SimpleNamespace(sleep=waits.append)
    try:
        return pull_data.fetch("select 1"), waits, len(calls)
    except Exception as e:
        return type(e), waits, len(calls)


slow = QueryCanceled("canceling statement due to statement timeout")
assert run([[(1,)]]) == ([{"n": 1}], [], 1), "a good read is asked once"
assert run([slow, [(1,)]]) == ([{"n": 1}], [20], 2), "one slow read is asked again"
assert run([slow, slow, [(1,)]]) == ([{"n": 1}], [20, 60], 3)
assert run([slow, slow, slow]) == (QueryCanceled, [20, 60], 3), "always slow still stops the run"
assert run([SyntaxProblem("x")]) == (SyntaxProblem, [], 1), "any other error stops at once"
print("test_pull_retry: ok")
