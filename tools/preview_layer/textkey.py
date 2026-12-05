"""Matching approved copy against the built page when numbers and dates moved (release R1, 4 Dec 2026).

The layer swaps a paragraph for its approved wording by the paragraph's old text. That old text carries prices, counts
and dates from the day the copy was written; when the database moves, the exact match fails. `blind` drops numbers and
dates from a text, so the old key still finds its paragraph; `carry` puts today's numbers and dates from the page into
the approved wording wherever it repeats a number or date of the old text."""
import re

DATE = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}, \d{4}"
NUM = r"\d+(?:[.,]\d+)*"
TOK = re.compile(f"({DATE}|{NUM})")


def blind(t):
    return TOK.sub("#", t)


def carry(old, now, new):
    """the approved `new` with each number or date of `old` that changed in `now` set to its value in `now`"""
    a, b = TOK.findall(old), TOK.findall(now)
    if len(a) != len(b):
        return new
    m = {}
    for x, y in zip(a, b):
        if x != y:
            if m.get(x, y) != y:  # one old value, two new ones: leave it
                m[x] = None
            else:
                m[x] = y
    for x, y in m.items():
        if y is not None:
            new = re.sub(r"(?<![\w.,])" + re.escape(x) + r"(?![\w]|[.,]\d)", y, new)
    return new


def lookup(left, k):
    """(old key, approved text) for the page text `k`: exact first, else the only key equal with numbers dropped"""
    if k in left:
        return k, left[k]
    bk = blind(k)
    hits = [o for o in left if blind(o) == bk]
    if len(hits) == 1:
        return hits[0], carry(hits[0], k, left[hits[0]])
    return None, None
