"""Strict runner for one preview layer script (release R1, 4 Dec 2026: no silent misses).

python3 strict.py <script.py> <log.json> [args...]

Runs the script as __main__ with sys.argv = [script, *args], after rewriting, in its syntax tree, every
`x.replace(old, new[, n])`, `re.sub(...)` and `re.subn(...)` call into a counting call. A call whose text is a page
(at least 2000 characters) and whose target is not in it is a miss. The script runs to its end either way; the counts
per call site go to <log.json>, and run.py fails the build on every call site that only missed, unless
`optional.txt` lists it with its reason. A call site that hits on some pages and misses on others is a per-page call
(a loop over pages where only some carry the target); run.py lists it and does not fail on it.
"""
import ast, json, re, sys

script, log = sys.argv[1], sys.argv[2]
SITES = {}  # "line:col" -> {"hit": n, "miss": n, "what": first target}
_re_sub, _re_subn = re.sub, re.subn


def _page(s):
    return isinstance(s, str) and len(s) >= 2000


def _note(site, hit, what):
    c = SITES.setdefault(site, {"hit": 0, "miss": 0, "what": what})
    c["hit" if hit else "miss"] += 1


def __pl_replace(site, obj, *a, **k):
    if _page(obj) and a and isinstance(a[0], str):
        _note(site, a[0] in obj, a[0][:120])
    return obj.replace(*a, **k)


def __pl_sub(site, fn, pattern, repl, string, *a, **k):
    out = fn(pattern, repl, string, *a, **k)
    if _page(string):
        res = out[0] if fn is _re_subn else out
        n = out[1] if fn is _re_subn else None
        flags = k.get("flags", a[1] if len(a) > 1 else 0)
        hit = (n > 0) if n is not None else (res != string or bool(re.search(pattern, string, flags or 0)))
        _note(site, hit, (pattern if isinstance(pattern, str) else pattern.pattern)[:120])
    return out


class T(ast.NodeTransformer):
    def visit_Call(self, node):
        self.generic_visit(node)
        f = node.func
        site = ast.Constant(f"{node.lineno}:{node.col_offset}")
        if isinstance(f, ast.Attribute) and f.attr == "replace" and len(node.args) >= 2 and not isinstance(f.value, ast.Constant):
            return ast.copy_location(ast.Call(ast.Name("__pl_replace", ast.Load()), [site, f.value, *node.args], node.keywords), node)
        if (isinstance(f, ast.Attribute) and f.attr in ("sub", "subn") and isinstance(f.value, ast.Name) and f.value.id == "re"
                and len(node.args) >= 3):
            fn = ast.Attribute(ast.Name("re", ast.Load()), f.attr, ast.Load())
            return ast.copy_location(ast.Call(ast.Name("__pl_sub", ast.Load()), [site, fn, *node.args], node.keywords), node)
        return node


src = open(script, encoding="utf-8").read()
tree = ast.fix_missing_locations(T().visit(ast.parse(src, script)))
sys.argv = [script, *sys.argv[3:]]
g = {"__name__": "__main__", "__file__": script, "__pl_replace": __pl_replace, "__pl_sub": __pl_sub}
try:
    exec(compile(tree, script, "exec"), g)
finally:
    json.dump(SITES, open(log, "w"), indent=1)
