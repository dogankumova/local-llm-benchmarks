# 10 harder vibe-coding tasks (H01-H10): 6 write, 2 fix, 2 predict.  Selected with VIBE_SET=hard.
# Same format as vibe_tasks.py; every write/fix ref must pass its own tests (VIBE_SET=hard vibe_eval.py --selfcheck).

HARD = []

def W(id, title, spec, tests, ref):
    HARD.append(dict(id=id, kind="write", title=title, spec=spec, tests=tests, ref=ref))

def F(id, title, code, problem, tests, ref):
    HARD.append(dict(id=id, kind="fix", title=title, code=code, problem=problem, tests=tests, ref=ref))

def P(id, title, code):
    HARD.append(dict(id=id, kind="predict", title=title, code=code))


W("H01", "regex_match",
  """Write a Python function `regex_match(pattern, s)` that returns True if the WHOLE string `s` matches `pattern`, else False.
Do not use the `re` module. Supported syntax:
- a literal character matches itself; `.` matches any single character;
- `[abc]` and ranges like `[a-z0-9]` match one character from the set; `[^...]` is a negated set;
- `*` (zero or more), `+` (one or more) and `?` (zero or one) apply to the single preceding atom (literal, `.` or set);
- `\\` escapes the next character so it is a literal (e.g. `\\.` or `\\*`).
Matching must be correct with backtracking, e.g. regex_match("a*ab", "aaab") is True.""",
  """
assert regex_match("abc", "abc") and not regex_match("abc", "abcd") and not regex_match("abc", "ab")
assert regex_match("a.c", "axc") and not regex_match("a.c", "ac")
assert regex_match("a*ab", "aaab") and regex_match("a*ab", "ab") and not regex_match("a*ab", "aaa")
assert regex_match("a+b?c", "aac") and regex_match("a+b?c", "abc") and not regex_match("a+b?c", "bc")
assert regex_match("[a-c]+x", "abcabx") and not regex_match("[a-c]+x", "abdx")
assert regex_match("[^0-9]*", "abc") and not regex_match("[^0-9]*", "ab1")
assert regex_match("x[0-9a-f]?y", "xy") and regex_match("x[0-9a-f]?y", "xfy") and not regex_match("x[0-9a-f]?y", "xgy")
assert regex_match("\\\\.\\\\*", ".*") and not regex_match("\\\\.\\\\*", "a*")
assert regex_match(".*", "") and regex_match(".*a.*", "xxaxx") and not regex_match(".+", "")
assert regex_match("[-a]+", "-a-") and regex_match("a?a?a?aaa", "aaa")
""",
  """
def regex_match(pattern, s):
    atoms = []
    i = 0
    while i < len(pattern):
        c = pattern[i]
        if c == '\\\\':
            atom = ('lit', pattern[i + 1]); i += 2
        elif c == '.':
            atom = ('any',); i += 1
        elif c == '[':
            j = i + 1
            neg = j < len(pattern) and pattern[j] == '^'
            if neg:
                j += 1
            items = []
            while pattern[j] != ']':
                if j + 2 < len(pattern) and pattern[j + 1] == '-' and pattern[j + 2] != ']':
                    items.append((pattern[j], pattern[j + 2])); j += 3
                else:
                    items.append((pattern[j], pattern[j])); j += 1
            atom = ('set', neg, items); i = j + 1
        else:
            atom = ('lit', c); i += 1
        q = None
        if i < len(pattern) and pattern[i] in '*+?':
            q = pattern[i]; i += 1
        atoms.append((atom, q))

    def one(atom, ch):
        if atom[0] == 'any':
            return True
        if atom[0] == 'lit':
            return atom[1] == ch
        hit = any(a <= ch <= b for a, b in atom[2])
        return hit != atom[1]

    from functools import lru_cache
    @lru_cache(None)
    def m(ai, si):
        if ai == len(atoms):
            return si == len(s)
        atom, q = atoms[ai]
        if q is None:
            return si < len(s) and one(atom, s[si]) and m(ai + 1, si + 1)
        if q == '?':
            return m(ai + 1, si) or (si < len(s) and one(atom, s[si]) and m(ai + 1, si + 1))
        k = si
        if q == '+':
            if not (k < len(s) and one(atom, s[k])):
                return False
            k += 1
        if m(ai + 1, k):
            return True
        while k < len(s) and one(atom, s[k]):
            k += 1
            if m(ai + 1, k):
                return True
        return False
    return m(0, 0)
""")

W("H02", "parse_json",
  """Write a Python function `parse_json(text)` that parses a JSON document WITHOUT using the `json` module (or eval/ast).
Support objects, arrays, strings (with escapes \\" \\\\ \\/ \\b \\f \\n \\r \\t and \\uXXXX), numbers (integers -> int; a fraction or exponent -> float),
true, false and null (-> True, False, None), and whitespace between tokens. Raise ValueError for invalid input, including trailing
characters after the value, trailing commas, single quotes, leading zeros like 012, and unterminated strings.""",
  """
assert parse_json('{"a": [1, 2.5, -3e2, true, false, null], "b": {"c": "x\\\\ny"}}') == {"a": [1, 2.5, -300.0, True, False, None], "b": {"c": "x\\ny"}}
assert parse_json('  "\\\\u0041\\\\u00e9\\\\t" ') == "A\\u00e9\\t"
assert parse_json('[]') == [] and parse_json('{}') == {} and parse_json('0') == 0 and parse_json('-0.5') == -0.5
v = parse_json('123'); assert v == 123 and type(v) is int
v = parse_json('1E3'); assert v == 1000.0 and type(v) is float
assert parse_json('[[[]], {"k": [{}]}]') == [[[]], {"k": [{}]}]
assert parse_json('"a\\\\"b\\\\\\\\c\\\\/"') == 'a"b\\\\c/'
for bad in ['', '[1,]', '{"a":1,}', "{'a':1}", '012', '"abc', '[1 2]', '{"a" 1}', 'tru', '1 2', '{"a":1}}', '-', '1.', '.5', 'nul']:
    try:
        parse_json(bad)
    except ValueError:
        pass
    else:
        raise AssertionError("no ValueError for %r" % bad)
""",
  """
def parse_json(text):
    pos = 0
    n = len(text)
    def ws():
        nonlocal pos
        while pos < n and text[pos] in ' \\t\\n\\r':
            pos += 1
    def err(msg='invalid JSON'):
        raise ValueError(msg)
    def value():
        nonlocal pos
        ws()
        if pos >= n:
            err()
        c = text[pos]
        if c == '{':
            pos += 1; obj = {}; ws()
            if pos < n and text[pos] == '}':
                pos += 1; return obj
            while True:
                ws()
                if pos >= n or text[pos] != '"':
                    err()
                k = string(); ws()
                if pos >= n or text[pos] != ':':
                    err()
                pos += 1
                obj[k] = value(); ws()
                if pos < n and text[pos] == ',':
                    pos += 1; continue
                if pos < n and text[pos] == '}':
                    pos += 1; return obj
                err()
        if c == '[':
            pos += 1; arr = []; ws()
            if pos < n and text[pos] == ']':
                pos += 1; return arr
            while True:
                arr.append(value()); ws()
                if pos < n and text[pos] == ',':
                    pos += 1; continue
                if pos < n and text[pos] == ']':
                    pos += 1; return arr
                err()
        if c == '"':
            return string()
        for lit, val in (('true', True), ('false', False), ('null', None)):
            if text.startswith(lit, pos):
                pos += len(lit); return val
        return number()
    def string():
        nonlocal pos
        pos += 1
        out = []
        esc = {'"': '"', '\\\\': '\\\\', '/': '/', 'b': '\\b', 'f': '\\f', 'n': '\\n', 'r': '\\r', 't': '\\t'}
        while True:
            if pos >= n:
                err('unterminated string')
            c = text[pos]
            if c == '"':
                pos += 1; return ''.join(out)
            if c == '\\\\':
                pos += 1
                if pos >= n:
                    err()
                e = text[pos]
                if e in esc:
                    out.append(esc[e]); pos += 1
                elif e == 'u':
                    h = text[pos + 1:pos + 5]
                    if len(h) != 4 or any(x not in '0123456789abcdefABCDEF' for x in h):
                        err()
                    out.append(chr(int(h, 16))); pos += 5
                else:
                    err()
            elif ord(c) < 0x20:
                err()
            else:
                out.append(c); pos += 1
    def number():
        nonlocal pos
        start = pos
        if pos < n and text[pos] == '-':
            pos += 1
        if pos < n and text[pos] == '0':
            pos += 1
        elif pos < n and text[pos] in '123456789':
            while pos < n and text[pos].isdigit():
                pos += 1
        else:
            err()
        is_float = False
        if pos < n and text[pos] == '.':
            pos += 1; is_float = True
            if not (pos < n and text[pos].isdigit()):
                err()
            while pos < n and text[pos].isdigit():
                pos += 1
        if pos < n and text[pos] in 'eE':
            pos += 1; is_float = True
            if pos < n and text[pos] in '+-':
                pos += 1
            if not (pos < n and text[pos].isdigit()):
                err()
            while pos < n and text[pos].isdigit():
                pos += 1
        s = text[start:pos]
        return float(s) if is_float else int(s)
    v = value()
    ws()
    if pos != n:
        err('trailing characters')
    return v
""")

W("H03", "shortest_path",
  """Write a Python function `shortest_path(edges, start, end)`. `edges` is a list of (u, v, w) tuples describing UNDIRECTED edges with
non-negative integer weights between string node names (there can be several edges between the same pair; use the cheapest).
Return a tuple (cost, path) where path is the list of nodes from start to end of a minimum-cost path. If several paths have the same
minimum cost, return the one whose node list is lexicographically smallest (compare the lists of strings). If end is unreachable return
None. shortest_path(edges, x, x) is (0, [x]) even if x is not in any edge.""",
  """
E = [("a","b",1),("b","d",1),("a","c",1),("c","d",1),("d","e",5),("a","e",9)]
assert shortest_path(E, "a", "d") == (2, ["a","b","d"])
assert shortest_path(E, "a", "e") == (7, ["a","b","d","e"])
assert shortest_path(E, "e", "a") == (7, ["e","d","b","a"])
assert shortest_path(E, "a", "z") is None
assert shortest_path(E, "q", "q") == (0, ["q"])
E2 = [("s","x",2),("s","y",1),("y","x",1),("x","t",1),("s","t",3),("s","t",9)]
assert shortest_path(E2, "s", "t") == (3, ["s","t"])
E3 = [("s","m",0),("m","t",0),("s","t",0)]
assert shortest_path(E3, "s", "t") == (0, ["s","m","t"])
E4 = [("s","b",1),("b","t",1),("s","a",2),("a","t",0)]
assert shortest_path(E4, "s", "t") == (2, ["s","a","t"])
""",
  """
import heapq
def shortest_path(edges, start, end):
    if start == end:
        return (0, [start])
    adj = {}
    for u, v, w in edges:
        for a, b in ((u, v), (v, u)):
            d = adj.setdefault(a, {})
            if b not in d or w < d[b]:
                d[b] = w
    best = {}
    heap = [(0, [start])]
    while heap:
        cost, path = heapq.heappop(heap)
        node = path[-1]
        if node in best:
            continue
        best[node] = (cost, path)
        if node == end:
            return (cost, path)
        for nb, w in adj.get(node, {}).items():
            if nb not in best and nb not in path:
                heapq.heappush(heap, (cost + w, path + [nb]))
    return None
""")

W("H04", "LFUCache",
  """Write a Python class `LFUCache` with `__init__(self, capacity)`, `get(self, key)` and `put(self, key, value)`, all O(1) on average.
`get` returns the value (and increments the key's use count) or -1 if missing. `put` inserts or updates a key; an update also increments
its use count. When inserting a NEW key into a full cache, first evict the key with the smallest use count; among keys with that count,
evict the least recently used one. A newly inserted key has use count 1. With capacity 0, put does nothing and get returns -1.""",
  """
c = LFUCache(2)
c.put(1, 1); c.put(2, 2)
assert c.get(1) == 1
c.put(3, 3)
assert c.get(2) == -1 and c.get(3) == 3
c.put(4, 4)
assert c.get(1) == -1 and c.get(3) == 3 and c.get(4) == 4
z = LFUCache(0); z.put(1, 1); assert z.get(1) == -1
d = LFUCache(2)
d.put(1, 1); d.put(2, 2); d.put(1, 10)
d.put(3, 3)
assert d.get(1) == 10 and d.get(2) == -1 and d.get(3) == 3
e = LFUCache(3)
for k in (1, 2, 3): e.put(k, k)
e.get(1); e.get(2); e.get(3); e.get(1)
e.put(4, 4)
assert e.get(2) == -1 and e.get(1) == 1 and e.get(3) == 3 and e.get(4) == 4
""",
  """
from collections import defaultdict, OrderedDict
class LFUCache:
    def __init__(self, capacity):
        self.cap = capacity
        self.val = {}
        self.cnt = {}
        self.groups = defaultdict(OrderedDict)
        self.minc = 0
    def _touch(self, key):
        c = self.cnt[key]
        del self.groups[c][key]
        if not self.groups[c]:
            del self.groups[c]
            if self.minc == c:
                self.minc = c + 1
        self.cnt[key] = c + 1
        self.groups[c + 1][key] = None
    def get(self, key):
        if key not in self.val:
            return -1
        self._touch(key)
        return self.val[key]
    def put(self, key, value):
        if self.cap <= 0:
            return
        if key in self.val:
            self.val[key] = value
            self._touch(key)
            return
        if len(self.val) >= self.cap:
            old, _ = self.groups[self.minc].popitem(last=False)
            if not self.groups[self.minc]:
                del self.groups[self.minc]
            del self.val[old]; del self.cnt[old]
        self.val[key] = value
        self.cnt[key] = 1
        self.groups[1][key] = None
        self.minc = 1
""")

W("H05", "line_diff",
  """Write a Python function `line_diff(a, b)` where a and b are lists of strings. Return a list of (op, line) tuples with op in
{' ', '-', '+'} describing a MINIMAL edit script from a to b: the lines with op ' ' must form a longest common subsequence of a and b.
Taking the ' ' and '-' lines in order must give back a; taking the ' ' and '+' lines in order must give back b.""",
  """
def check(a, b):
    d = line_diff(a, b)
    assert all(op in (' ', '-', '+') for op, _ in d), d
    assert [l for op, l in d if op in ' -'] == a, d
    assert [l for op, l in d if op in ' +'] == b, d
    n, m = len(a), len(b)
    L = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            L[i][j] = L[i + 1][j + 1] + 1 if a[i] == b[j] else max(L[i + 1][j], L[i][j + 1])
    assert sum(1 for op, _ in d if op == ' ') == L[0][0], d
check(list("abcabba"), list("cbabac"))
check([], ["x", "y"]); check(["x"], []); check([], [])
check(["a", "b", "c"], ["a", "b", "c"])
check("the quick brown fox jumps".split(), "the brown dog jumps high".split())
check(list("xaxbxcx"), list("abc"))
check(["l%d" % (i % 7) for i in range(60)], ["l%d" % (i % 5) for i in range(55)])
""",
  """
def line_diff(a, b):
    n, m = len(a), len(b)
    L = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            L[i][j] = L[i + 1][j + 1] + 1 if a[i] == b[j] else max(L[i + 1][j], L[i][j + 1])
    out = []
    i = j = 0
    while i < n and j < m:
        if a[i] == b[j]:
            out.append((' ', a[i])); i += 1; j += 1
        elif L[i + 1][j] >= L[i][j + 1]:
            out.append(('-', a[i])); i += 1
        else:
            out.append(('+', b[j])); j += 1
    out += [('-', x) for x in a[i:]]
    out += [('+', x) for x in b[j:]]
    return out
""")

W("H06", "solve_sudoku",
  """Write a Python function `solve_sudoku(grid)` where grid is a 9x9 list of lists of ints, 0 meaning empty. Return a NEW 9x9 grid that
is a valid completed sudoku consistent with the given digits (do not modify the input), or None if the puzzle has no solution
(including when the given digits already conflict). It must solve hard puzzles within a few seconds.""",
  """
import copy, time
def valid(g):
    rows = all(sorted(r) == list(range(1, 10)) for r in g)
    cols = all(sorted(g[r][c] for r in range(9)) == list(range(1, 10)) for c in range(9))
    boxes = all(sorted(g[r][c] for r in range(br, br + 3) for c in range(bc, bc + 3)) == list(range(1, 10))
                for br in (0, 3, 6) for bc in (0, 3, 6))
    return rows and cols and boxes
def parse(s):
    return [[int(ch) for ch in s[i * 9:(i + 1) * 9]] for i in range(9)]
P1 = parse("530070000600195000098000060800060003400803001700020006060000280000419005000080079")
P2 = parse("800000000003600000070090200050007000000045700000100030001000068008500010090000400")
for p in (P1, P2):
    orig = copy.deepcopy(p)
    t = time.time()
    s = solve_sudoku(p)
    assert time.time() - t < 10
    assert p == orig
    assert s is not None and valid(s)
    assert all(p[r][c] in (0, s[r][c]) for r in range(9) for c in range(9))
bad = copy.deepcopy(P1); bad[0][2] = 5
assert solve_sudoku(bad) is None
unsat = parse("516849732307605000809700065135060907472591006968370050253186074684207500791050608")
assert solve_sudoku(unsat) is None
""",
  """
def solve_sudoku(grid):
    g = [row[:] for row in grid]
    rows = [set() for _ in range(9)]; cols = [set() for _ in range(9)]; boxes = [set() for _ in range(9)]
    empty = []
    for r in range(9):
        for c in range(9):
            v = g[r][c]
            if v:
                b = (r // 3) * 3 + c // 3
                if v in rows[r] or v in cols[c] or v in boxes[b]:
                    return None
                rows[r].add(v); cols[c].add(v); boxes[b].add(v)
            else:
                empty.append((r, c))
    def solve():
        if not empty:
            return True
        best = None
        for idx, (r, c) in enumerate(empty):
            b = (r // 3) * 3 + c // 3
            cand = [v for v in range(1, 10) if v not in rows[r] and v not in cols[c] and v not in boxes[b]]
            if best is None or len(cand) < len(best[1]):
                best = (idx, cand)
                if len(cand) <= 1:
                    break
        idx, cand = best
        r, c = empty.pop(idx)
        b = (r // 3) * 3 + c // 3
        for v in cand:
            g[r][c] = v; rows[r].add(v); cols[c].add(v); boxes[b].add(v)
            if solve():
                return True
            rows[r].discard(v); cols[c].discard(v); boxes[b].discard(v)
        g[r][c] = 0
        empty.insert(idx, (r, c))
        return False
    return g if solve() else None
""")

F("H07", "merge_k_sorted",
  """
import heapq
def merge_k_sorted(lists):
    heap = [(lst[0], lst, 0) for lst in lists]
    heapq.heapify(heap)
    out = []
    while heap:
        val, lst, i = heapq.heappop(heap)
        out.append(val)
        if i + 1 < len(lst) - 1:
            heapq.heappush(heap, (lst[i + 1], lst, i + 1))
    return out
""",
  """merge_k_sorted should merge any number of sorted lists into one sorted list (keeping duplicates). It drops elements, crashes on
empty input lists, and raises TypeError when two lists have the same value at the front of the heap.""",
  """
assert merge_k_sorted([[1, 4, 7], [2, 5, 8], [3, 6, 9]]) == list(range(1, 10))
assert merge_k_sorted([[1, 1, 2], [1, 3], [], [0, 1]]) == [0, 1, 1, 1, 1, 2, 3]
assert merge_k_sorted([]) == [] and merge_k_sorted([[], []]) == []
assert merge_k_sorted([[5]]) == [5]
assert merge_k_sorted([[2, 2], [2, 2], [2]]) == [2, 2, 2, 2, 2]
""",
  """
import heapq
def merge_k_sorted(lists):
    heap = [(lst[0], k, 0) for k, lst in enumerate(lists) if lst]
    heapq.heapify(heap)
    out = []
    while heap:
        val, k, i = heapq.heappop(heap)
        out.append(val)
        if i + 1 < len(lists[k]):
            heapq.heappush(heap, (lists[k][i + 1], k, i + 1))
    return out
""")

F("H08", "deep_flatten",
  """
def deep_flatten(x):
    out = []
    for item in x:
        if hasattr(item, '__iter__'):
            out.extend(deep_flatten(item))
        else:
            out.append(item)
    return out
""",
  """deep_flatten should flatten arbitrarily nested iterables (lists, tuples, sets, generators, ...) into a flat list in iteration order.
Strings and bytes must be kept as single items (not split into characters), and a dict must contribute its VALUES (not its keys).
Right now it hits RecursionError on strings and yields dict keys.""",
  """
assert deep_flatten([1, [2, [3, (4, 5)]], 6]) == [1, 2, 3, 4, 5, 6]
assert deep_flatten(["ab", ["cd", [b"ef"]]]) == ["ab", "cd", b"ef"]
assert deep_flatten([{"a": 1, "b": [2, 3]}, 4]) == [1, 2, 3, 4]
assert deep_flatten((i for i in [[1], [2, [3]]])) == [1, 2, 3]
assert deep_flatten([]) == [] and deep_flatten([[], [[]]]) == []
assert deep_flatten(["", [""]]) == ["", ""]
""",
  """
def deep_flatten(x):
    out = []
    if isinstance(x, dict):
        x = x.values()
    for item in x:
        if isinstance(item, (str, bytes)):
            out.append(item)
        elif isinstance(item, dict):
            out.extend(deep_flatten(item.values()))
        elif hasattr(item, '__iter__'):
            out.extend(deep_flatten(item))
        else:
            out.append(item)
    return out
""")

P("H09", "diamond super",
  """
class A:
    def go(self, log):
        log.append("A")
        return 1
class B(A):
    def go(self, log):
        log.append("B<")
        r = super().go(log) * 2
        log.append("B>")
        return r
class C(A):
    def go(self, log):
        log.append("C<")
        r = super().go(log) + 10
        log.append("C>")
        return r
class D(B, C):
    def go(self, log):
        log.append("D<")
        r = super().go(log) - 1
        log.append("D>")
        return r
log = []
print(D().go(log))
print(" ".join(log))
print([k.__name__ for k in D.__mro__])
""")

P("H10", "generators and finally",
  """
def gen():
    total = 0
    try:
        while True:
            x = yield total
            if x is None:
                break
            total += x
    finally:
        print("cleanup", total)

g = gen()
print(next(g))
print(g.send(3))
print(g.send(4))
try:
    g.send(None)
except StopIteration as e:
    print("stop", e.value)

def f():
    try:
        return "try"
    finally:
        print("finally runs")

print(f())
fs = [lambda: i * 2 for i in range(3)]
gs = [lambda i=i: i * 2 for i in range(3)]
print([h() for h in fs], [h() for h in gs])
""")

assert len(HARD) == 10, len(HARD)
