#!/usr/bin/env python3
"""A shop gone from the data keeps its row and its compare column, never its old price (preview_layer/base.py)."""
import importlib.util
import json
import tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location("base", Path(__file__).resolve().parent / "preview_layer" / "base.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


def tr(slug, price, checks="lab fresh"):
    return (f'<tr data-c="{checks}" data-m="{price}"><td><a class="name" href="/sellers/{slug}/">X</a></td>'
            f'<td class="num sl-from" data-l="From">${price}/mg</td></tr>')


with tempfile.TemporaryDirectory() as t:
    root = Path(t)
    (root / "sellers").mkdir()
    (root / "compare").mkdir()
    (root / "sellers" / "index.html").write_text("<table>" + tr("gone-shop", "0.02") + tr("open-shop", "0.05") + "</table>", encoding="utf-8")
    (root / "compare" / "data.json").write_text(json.dumps({f"s.{s}": {"c": [["Products", "5"], ["Per mg", "$0.02 to $9.00"]]} for s in ("gone-shop", "open-shop")}))
    assert base.old_prices_off(root, {"gone-shop", "not-listed"}) == ["gone-shop"]
    html = (root / "sellers" / "index.html").read_text(encoding="utf-8")
    assert html == ("<table>" + tr("gone-shop", "0.02", "lab").replace('data-m="0.02"', 'data-m=""').replace("$0.02/mg", "unknown")
                    + tr("open-shop", "0.05") + "</table>"), html
    d = json.loads((root / "compare" / "data.json").read_text())
    assert d["s.gone-shop"]["c"] == [["Products", "5"], ["Per mg", "Unknown"]] and d["s.open-shop"]["c"][1][1] == "$0.02 to $9.00"
    (root / "sellers" / "index.html").write_text('<tr data-m="1"><td><a href="/sellers/gone-shop/">X</a></td></tr>')
    try:
        base.old_prices_off(root, {"gone-shop"})
    except SystemExit as e:
        assert "no price cell" in str(e)
    else:
        raise AssertionError("a row without a price cell must stop the build")
print("test_gone_prices: ok")
