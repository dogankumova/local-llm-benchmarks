# 30 vibe-coding tasks: 14 write, 10 fix, 6 predict. Every write/fix task has a reference solution (ref) that
# must pass its own tests (python vibe_eval.py --selfcheck); predict answers are computed by running the snippet.

TASKS = []

def W(id, title, spec, tests, ref):
    TASKS.append(dict(id=id, kind="write", title=title, spec=spec, tests=tests, ref=ref))

def F(id, title, code, problem, tests, ref):
    TASKS.append(dict(id=id, kind="fix", title=title, code=code, problem=problem, tests=tests, ref=ref))

def P(id, title, code):
    TASKS.append(dict(id=id, kind="predict", title=title, code=code))

# ---------------------------------------------------------------- WRITE (14)
W("W01", "parse_duration",
  """Write a Python function `parse_duration(s)` that converts a duration string into a total number of seconds (int).
The string is one or more parts of the form <digits><unit> with unit d (days), h (hours), m (minutes) or s (seconds),
optionally separated by spaces, with optional leading/trailing whitespace. Examples: "1h30m15s" -> 5415, "2d 3h" -> 183600, "90m" -> 5400.
Raise ValueError for an empty string, a number without a unit ("10"), an unknown unit ("5x"), or anything else that does not match.""",
  """
assert parse_duration("1h30m15s") == 5415
assert parse_duration("45s") == 45
assert parse_duration("2d 3h") == 2*86400 + 3*3600
assert parse_duration("90m") == 5400
assert parse_duration("  1h 1m ") == 3660
assert parse_duration("0s") == 0
for bad in ["", "abc", "5x", "h", "1h 2z", "10", "   "]:
    try:
        parse_duration(bad)
    except ValueError:
        pass
    else:
        raise AssertionError("no ValueError for %r" % bad)
""",
  """
import re
def parse_duration(s):
    if not re.fullmatch(r'\\s*(?:\\d+\\s*[dhms]\\s*)+', s):
        raise ValueError(s)
    mult = {'d': 86400, 'h': 3600, 'm': 60, 's': 1}
    return sum(int(n) * mult[u] for n, u in re.findall(r'(\\d+)\\s*([dhms])', s))
""")

W("W02", "LRUCache",
  """Write a Python class `LRUCache` with `__init__(self, capacity)` (capacity >= 1), `get(self, key)` and `put(self, key, value)`.
`get` returns the value or -1 if the key is missing, and marks the key as most recently used. `put` inserts or updates a key (also marking it
most recently used) and, if the cache then holds more than `capacity` keys, evicts the least recently used one. Both operations must be O(1).""",
  """
c = LRUCache(2)
c.put(1, 1); c.put(2, 2)
assert c.get(1) == 1
c.put(3, 3)
assert c.get(2) == -1
c.put(4, 4)
assert c.get(1) == -1
assert c.get(3) == 3
assert c.get(4) == 4
d = LRUCache(2)
d.put(1, 1); d.put(2, 2); d.put(1, 10); d.put(3, 3)
assert d.get(1) == 10
assert d.get(2) == -1
e = LRUCache(1)
e.put("a", 1); e.put("b", 2)
assert e.get("a") == -1 and e.get("b") == 2
""",
  """
from collections import OrderedDict
class LRUCache:
    def __init__(self, capacity):
        self.cap = capacity
        self.d = OrderedDict()
    def get(self, key):
        if key not in self.d:
            return -1
        self.d.move_to_end(key)
        return self.d[key]
    def put(self, key, value):
        self.d[key] = value
        self.d.move_to_end(key)
        if len(self.d) > self.cap:
            self.d.popitem(last=False)
""")

W("W03", "merge_intervals",
  """Write a Python function `merge_intervals(intervals)` that takes a list of [start, end] pairs (lists or tuples, start <= end, in any order)
and returns a new list of merged [start, end] lists sorted by start. Intervals that overlap or merely touch (one ends exactly where the next
starts) are merged. The input must not be modified. An empty input returns [].""",
  """
assert merge_intervals([[1,3],[2,6],[8,10],[15,18]]) == [[1,6],[8,10],[15,18]]
assert merge_intervals([[1,4],[4,5]]) == [[1,5]]
assert merge_intervals([[5,6],[1,2],[2,3]]) == [[1,3],[5,6]]
assert merge_intervals([]) == []
assert merge_intervals([[1,10],[2,3]]) == [[1,10]]
assert merge_intervals([(1,2),(3,4)]) == [[1,2],[3,4]]
orig = [[5,6],[1,2],[2,3]]
snapshot = [list(x) for x in orig]
merge_intervals(orig)
assert orig == snapshot
""",
  """
def merge_intervals(intervals):
    out = []
    for s, e in sorted((list(i) for i in intervals), key=lambda x: x[0]):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
""")

W("W04", "roman numerals",
  """Write two Python functions: `int_to_roman(n)` converting an integer 1..3999 to a standard Roman numeral (with subtractive notation such as IV, IX, XL, XC, CD, CM),
and `roman_to_int(s)` converting a valid Roman numeral string back to an int. `int_to_roman` must raise ValueError for values outside 1..3999.""",
  """
assert roman_to_int("MCMXCIV") == 1994
assert roman_to_int("III") == 3
assert roman_to_int("LVIII") == 58
assert int_to_roman(1994) == "MCMXCIV"
assert int_to_roman(3999) == "MMMCMXCIX"
assert int_to_roman(4) == "IV" and int_to_roman(9) == "IX" and int_to_roman(40) == "XL"
assert all(roman_to_int(int_to_roman(n)) == n for n in range(1, 4000))
for bad in (0, 4000, -5):
    try:
        int_to_roman(bad)
    except ValueError:
        pass
    else:
        raise AssertionError("no ValueError for %r" % bad)
""",
  """
_R = [(1000,'M'),(900,'CM'),(500,'D'),(400,'CD'),(100,'C'),(90,'XC'),(50,'L'),(40,'XL'),(10,'X'),(9,'IX'),(5,'V'),(4,'IV'),(1,'I')]
def int_to_roman(n):
    if not isinstance(n, int) or n < 1 or n > 3999:
        raise ValueError(n)
    out = []
    for v, s in _R:
        while n >= v:
            out.append(s); n -= v
    return ''.join(out)
def roman_to_int(s):
    vals = {'I':1,'V':5,'X':10,'L':50,'C':100,'D':500,'M':1000}
    total = 0
    for i, ch in enumerate(s):
        v = vals[ch]
        if i + 1 < len(s) and vals[s[i+1]] > v:
            total -= v
        else:
            total += v
    return total
""")

W("W05", "flatten_dict",
  """Write a Python function `flatten_dict(d, sep=".")` that flattens a nested dictionary (string keys) into a single-level dict whose keys are the paths joined with `sep`.
Only dict values are descended into; lists and other values are kept as they are. An empty nested dict is kept as the value `{}` under its path.""",
  """
assert flatten_dict({"a": {"b": 1, "c": {"d": 2}}, "e": 3}) == {"a.b": 1, "a.c.d": 2, "e": 3}
assert flatten_dict({"a": {"b": {"c": 1}}}, sep="/") == {"a/b/c": 1}
assert flatten_dict({"a": [1, 2], "b": {"c": [3]}}) == {"a": [1, 2], "b.c": [3]}
assert flatten_dict({"a": {}}) == {"a": {}}
assert flatten_dict({}) == {}
assert flatten_dict({"x": None, "y": {"z": None}}) == {"x": None, "y.z": None}
""",
  """
def flatten_dict(d, sep="."):
    out = {}
    def rec(prefix, cur):
        for k, v in cur.items():
            key = prefix + sep + k if prefix else k
            if isinstance(v, dict) and v:
                rec(key, v)
            else:
                out[key] = v
    rec("", d)
    return out
""")

W("W06", "eval_expr",
  """Write a Python function `eval_expr(s)` that evaluates an arithmetic expression string and returns a float. Support + - * / , parentheses, unary minus and plus,
decimal numbers, arbitrary spaces, and normal precedence (* and / before + and -, left to right). Do NOT use eval(), exec() or ast.
Raise ValueError for malformed input (empty string, "1+", "(1+2", "1+a", "2 3") and let a division by zero raise ZeroDivisionError.""",
  """
def close(a, b): return abs(a - b) < 1e-9
assert close(eval_expr("1+2*3"), 7)
assert close(eval_expr("(1+2)*3"), 9)
assert close(eval_expr("-3+5"), 2)
assert close(eval_expr("2*-3"), -6)
assert close(eval_expr("10/4"), 2.5)
assert close(eval_expr("2*(3+4)*5"), 70)
assert close(eval_expr(" 1 + 1 "), 2)
assert close(eval_expr("-(2+3)"), -5)
assert close(eval_expr("1.5*2"), 3.0)
assert close(eval_expr("3 - -2"), 5)
assert close(eval_expr("((2))"), 2)
assert close(eval_expr("8/4/2"), 1)
assert close(eval_expr("2-3-4"), -5)
assert isinstance(eval_expr("4"), float)
for bad in ["", "1+", "(1+2", "1+a", "2 3", "*2"]:
    try:
        eval_expr(bad)
    except ValueError:
        pass
    else:
        raise AssertionError("no ValueError for %r" % bad)
try:
    eval_expr("1/0")
except ZeroDivisionError:
    pass
else:
    raise AssertionError("no ZeroDivisionError")
""",
  """
def eval_expr(s):
    tokens = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c.isspace():
            i += 1
        elif c in "+-*/()":
            tokens.append(c); i += 1
        elif c.isdigit() or c == ".":
            j = i
            while j < n and (s[j].isdigit() or s[j] == "."):
                j += 1
            tokens.append(float(s[i:j]))
            i = j
        else:
            raise ValueError("bad char")
    pos = 0
    def peek():
        return tokens[pos] if pos < len(tokens) else None
    def expr():
        nonlocal pos
        v = term()
        while peek() in ("+", "-"):
            op = tokens[pos]; pos += 1
            r = term()
            v = v + r if op == "+" else v - r
        return v
    def term():
        nonlocal pos
        v = factor()
        while peek() in ("*", "/"):
            op = tokens[pos]; pos += 1
            r = factor()
            v = v * r if op == "*" else v / r
        return v
    def factor():
        nonlocal pos
        t = peek()
        if t == "-":
            pos += 1; return -factor()
        if t == "+":
            pos += 1; return factor()
        if t == "(":
            pos += 1
            v = expr()
            if peek() != ")":
                raise ValueError("missing )")
            pos += 1
            return v
        if isinstance(t, float):
            pos += 1; return t
        raise ValueError("unexpected")
    if not tokens:
        raise ValueError("empty")
    v = expr()
    if pos != len(tokens):
        raise ValueError("trailing")
    return v
""")

W("W07", "spiral_order",
  """Write a Python function `spiral_order(matrix)` that takes a rectangular list of lists and returns its elements in clockwise spiral order starting at the top-left.
An empty matrix or a matrix of empty rows returns [].""",
  """
assert spiral_order([[1,2,3],[4,5,6],[7,8,9]]) == [1,2,3,6,9,8,7,4,5]
assert spiral_order([[1,2,3,4],[5,6,7,8],[9,10,11,12]]) == [1,2,3,4,8,12,11,10,9,5,6,7]
assert spiral_order([[1,2,3]]) == [1,2,3]
assert spiral_order([[1],[2],[3]]) == [1,2,3]
assert spiral_order([[7]]) == [7]
assert spiral_order([]) == []
assert spiral_order([[]]) == []
assert spiral_order([[1,2],[3,4],[5,6]]) == [1,2,4,6,5,3]
""",
  """
def spiral_order(matrix):
    if not matrix or not matrix[0]:
        return []
    out = []
    top, bottom, left, right = 0, len(matrix) - 1, 0, len(matrix[0]) - 1
    while top <= bottom and left <= right:
        for j in range(left, right + 1): out.append(matrix[top][j])
        top += 1
        for i in range(top, bottom + 1): out.append(matrix[i][right])
        right -= 1
        if top <= bottom:
            for j in range(right, left - 1, -1): out.append(matrix[bottom][j])
            bottom -= 1
        if left <= right:
            for i in range(bottom, top - 1, -1): out.append(matrix[i][left])
            left += 1
    return out
""")

W("W08", "topo_sort",
  """Write a Python function `topo_sort(graph)` where `graph` is a dict mapping each node (string) to a list of the nodes it depends on (they must come first).
Nodes that appear only inside dependency lists also count as nodes. Return a list of all nodes such that every node comes after its dependencies.
To make the result deterministic, whenever several nodes are available choose the alphabetically smallest one. Raise ValueError if there is a cycle (including a self-dependency).""",
  """
assert topo_sort({"a": ["b", "c"], "b": ["c"], "c": []}) == ["c", "b", "a"]
assert topo_sort({"x": [], "y": [], "z": ["x"]}) == ["x", "y", "z"]
assert topo_sort({"app": ["lib", "util"], "lib": ["core"], "util": ["core"], "core": []}) == ["core", "lib", "util", "app"]
assert topo_sort({"a": ["b"]}) == ["b", "a"]
assert topo_sort({}) == []
for bad in ({"a": ["b"], "b": ["a"]}, {"a": ["a"]}, {"a": ["b"], "b": ["c"], "c": ["a"]}):
    try:
        topo_sort(bad)
    except ValueError:
        pass
    else:
        raise AssertionError("no ValueError for %r" % (bad,))
""",
  """
import heapq
def topo_sort(graph):
    nodes = set(graph)
    for deps in graph.values():
        nodes.update(deps)
    indeg = {n: 0 for n in nodes}
    rev = {n: [] for n in nodes}
    for n, deps in graph.items():
        for d in set(deps):
            indeg[n] += 1
            rev[d].append(n)
    h = [n for n in nodes if indeg[n] == 0]
    heapq.heapify(h)
    out = []
    while h:
        n = heapq.heappop(h)
        out.append(n)
        for m in rev[n]:
            indeg[m] -= 1
            if indeg[m] == 0:
                heapq.heappush(h, m)
    if len(out) != len(nodes):
        raise ValueError("cycle")
    return out
""")

W("W09", "wrap_text",
  """Write a Python function `wrap_text(text, width)` that greedily word-wraps `text` and returns a list of lines. Words are separated by any whitespace; lines join words with a single space
and never exceed `width` characters, except that a single word longer than `width` goes on a line of its own (it is not split). Empty or whitespace-only text returns [].""",
  """
assert wrap_text("the quick brown fox jumps over the lazy dog", 10) == ["the quick", "brown fox", "jumps over", "the lazy", "dog"]
assert wrap_text("aaaaaaa bb c", 5) == ["aaaaaaa", "bb c"]
assert wrap_text("  a   b ", 3) == ["a b"]
assert wrap_text("", 10) == []
assert wrap_text("   \\n ", 10) == []
assert wrap_text("abc def", 7) == ["abc def"]
assert wrap_text("abc def", 6) == ["abc", "def"]
assert wrap_text("one\\ttwo\\nthree", 20) == ["one two three"]
""",
  """
def wrap_text(text, width):
    lines = []
    cur = ""
    for w in text.split():
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines
""")

W("W10", "parse_csv_line",
  """Write a Python function `parse_csv_line(line)` that splits one line of CSV into a list of strings, without using the csv module. Fields are separated by commas.
A field may be wrapped in double quotes; inside quotes commas are literal and a doubled quote ("") stands for one literal quote. Whitespace is preserved exactly.
There are no newlines inside the line. An empty line returns [""].""",
  '''
assert parse_csv_line('a,b,c') == ['a', 'b', 'c']
assert parse_csv_line('a,"b,c",d') == ['a', 'b,c', 'd']
assert parse_csv_line('"he said ""hi""",x') == ['he said "hi"', 'x']
assert parse_csv_line(',,') == ['', '', '']
assert parse_csv_line('') == ['']
assert parse_csv_line('"",a') == ['', 'a']
assert parse_csv_line(' a , b ') == [' a ', ' b ']
assert parse_csv_line('"a"') == ['a']
assert parse_csv_line('x,"""",y') == ['x', '"', 'y']
''',
  """
def parse_csv_line(line):
    fields = []
    cur = []
    inq = False
    i = 0
    n = len(line)
    while i < n:
        c = line[i]
        if inq:
            if c == '"':
                if i + 1 < n and line[i+1] == '"':
                    cur.append('"'); i += 2; continue
                inq = False
            else:
                cur.append(c)
        else:
            if c == '"':
                inq = True
            elif c == ',':
                fields.append(''.join(cur)); cur = []
            else:
                cur.append(c)
        i += 1
    fields.append(''.join(cur))
    return fields
""")

W("W11", "RateLimiter",
  """Write a Python class `RateLimiter` with `__init__(self, max_calls, period, clock)` and `allow(self)`. `clock` is a function returning the current time in seconds (float).
`allow()` returns True and records the call if fewer than `max_calls` allowed calls were made in the last `period` seconds, otherwise it returns False (rejected calls are not recorded).
Use a sliding window: a call made at time t0 stops counting once now - t0 >= period.""",
  """
t = [0.0]
clock = lambda: t[0]
rl = RateLimiter(3, 10, clock)
assert [rl.allow() for _ in range(4)] == [True, True, True, False]
t[0] = 9.99
assert rl.allow() is False
t[0] = 10
assert [rl.allow() for _ in range(4)] == [True, True, True, False]
t2 = [0.0]
rl2 = RateLimiter(2, 5, lambda: t2[0])
seq = [(0, True), (1, True), (2, False), (5, True), (5.5, False), (6, True)]
for when, want in seq:
    t2[0] = when
    assert rl2.allow() is want, (when, want)
""",
  """
from collections import deque
class RateLimiter:
    def __init__(self, max_calls, period, clock):
        self.m = max_calls; self.p = period; self.c = clock; self.q = deque()
    def allow(self):
        now = self.c()
        while self.q and now - self.q[0] >= self.p:
            self.q.popleft()
        if len(self.q) < self.m:
            self.q.append(now)
            return True
        return False
""")

W("W12", "group_anagrams",
  """Write a Python function `group_anagrams(words)` that groups words that are anagrams of each other. Return a list of groups (each a list of words). Inside each group sort the words alphabetically
(duplicates are kept); sort the groups by their first word. An empty list returns [].""",
  """
assert group_anagrams(["eat","tea","tan","ate","nat","bat"]) == [["ate","eat","tea"],["bat"],["nat","tan"]]
assert group_anagrams([]) == []
assert group_anagrams(["a"]) == [["a"]]
assert group_anagrams(["ab","ba","ab"]) == [["ab","ab","ba"]]
assert group_anagrams(["listen","silent","enlist","google","gogole"]) == [["enlist","listen","silent"],["gogole","google"]]
""",
  """
def group_anagrams(words):
    d = {}
    for w in words:
        d.setdefault(''.join(sorted(w)), []).append(w)
    return sorted((sorted(g) for g in d.values()), key=lambda g: g[0])
""")

W("W13", "top_k_frequent",
  """Write a Python function `top_k_frequent(words, k)` that returns the `k` most frequent words as a list, most frequent first. Words with equal frequency are ordered alphabetically.
If there are fewer than `k` distinct words, return all of them. An empty list returns [].""",
  """
assert top_k_frequent(["i","love","leetcode","i","love","coding"], 2) == ["i","love"]
assert top_k_frequent(["the","day","is","sunny","the","the","the","sunny","is","is"], 4) == ["the","is","sunny","day"]
assert top_k_frequent(["a","b"], 5) == ["a","b"]
assert top_k_frequent([], 3) == []
assert top_k_frequent(["b","a","c","a"], 1) == ["a"]
assert top_k_frequent(["b","a","c"], 2) == ["a","b"]
""",
  """
from collections import Counter
def top_k_frequent(words, k):
    c = Counter(words)
    return [w for w, _ in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:k]]
""")

W("W14", "compress_ranges",
  """Write a Python function `compress_ranges(nums)` that takes a list of integers (possibly unsorted, possibly with duplicates, possibly negative) and returns a string describing the sorted distinct values,
where each run of consecutive integers of length 2 or more is written as "first-last" and single values as the number, joined by commas with no spaces. Example: [1,2,3,5,7,8,9] -> "1-3,5,7-9".
An empty list returns "".""",
  """
assert compress_ranges([1,2,3,5,7,8,9]) == "1-3,5,7-9"
assert compress_ranges([5,3,1,2,2,1]) == "1-3,5"
assert compress_ranges([10]) == "10"
assert compress_ranges([]) == ""
assert compress_ranges([1,2]) == "1-2"
assert compress_ranges([-2,-1,0,1]) == "-2-1"
assert compress_ranges([1,3,5]) == "1,3,5"
""",
  """
def compress_ranges(nums):
    xs = sorted(set(nums))
    out = []
    i = 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[j+1] == xs[j] + 1:
            j += 1
        out.append(str(xs[i]) if i == j else f"{xs[i]}-{xs[j]}")
        i = j + 1
    return ",".join(out)
""")

# ---------------------------------------------------------------- FIX (10)
F("F01", "binary_search",
  """def binary_search(arr, target):
    lo, hi = 0, len(arr) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
""",
  "binary_search should return the index of target in the sorted list arr, or -1 if it is absent, but it sometimes misses elements that are present.",
  """
for n in range(0, 12):
    arr = list(range(0, n * 2, 2))
    for i, v in enumerate(arr):
        assert binary_search(arr, v) == i, (arr, v)
    assert binary_search(arr, -1) == -1
    assert binary_search(arr, 1) == -1
    assert binary_search(arr, n * 2 + 5) == -1
assert binary_search([], 3) == -1
""",
  """
def binary_search(arr, target):
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
""")

F("F02", "add_tag",
  """def add_tag(tag, tags=[]):
    tags.append(tag)
    return tags
""",
  "Calling add_tag('a') and then add_tag('b') should give ['a'] and then ['b'] (each call without a list starts a fresh list), but the second call returns ['a', 'b']. If a list is passed in, the tag is appended to that list and it is returned.",
  """
assert add_tag("a") == ["a"]
assert add_tag("b") == ["b"]
lst = ["x"]
r = add_tag("y", lst)
assert r == ["x", "y"] and r is lst
assert add_tag("c") == ["c"]
""",
  """
def add_tag(tag, tags=None):
    if tags is None:
        tags = []
    tags.append(tag)
    return tags
""")

F("F03", "moving_average",
  """def moving_average(nums, k):
    result = []
    for i in range(len(nums)):
        window = nums[i:i + k]
        result.append(sum(window) / k)
    return result
""",
  "moving_average(nums, k) should return the averages of every full window of k consecutive numbers (so len(nums) - k + 1 values), but it also returns bogus values for the incomplete windows at the end. If k > len(nums) return []; if k <= 0 raise ValueError.",
  """
assert moving_average([1,2,3,4,5], 3) == [2.0, 3.0, 4.0]
assert moving_average([1,2,3], 1) == [1.0, 2.0, 3.0]
assert moving_average([1,2], 3) == []
assert moving_average([], 2) == []
assert moving_average([4,4,4,4], 4) == [4.0]
for bad in (0, -1):
    try:
        moving_average([1,2,3], bad)
    except ValueError:
        pass
    else:
        raise AssertionError("no ValueError")
""",
  """
def moving_average(nums, k):
    if k <= 0:
        raise ValueError(k)
    return [sum(nums[i:i+k]) / k for i in range(len(nums) - k + 1)]
""")

F("F04", "is_palindrome",
  """def is_palindrome(s):
    s = s.lower()
    return s == s[::-1]
""",
  "is_palindrome should ignore case and every character that is not a letter or digit, so 'A man, a plan, a canal: Panama' is a palindrome, but the current version only handles case.",
  """
assert is_palindrome("A man, a plan, a canal: Panama") is True
assert is_palindrome("race a car") is False
assert is_palindrome("") is True
assert is_palindrome("No 'x' in Nixon") is True
assert is_palindrome("ab") is False
assert is_palindrome("0P") is False
assert is_palindrome("!!!") is True
""",
  """
def is_palindrome(s):
    t = [c.lower() for c in s if c.isalnum()]
    return t == t[::-1]
""")

F("F05", "dedupe",
  """def dedupe(items):
    return sorted(set(items))
""",
  "dedupe should remove duplicates from a list of hashable items while keeping the order of first appearance (for example [3, 1, 3, 2, 1] -> [3, 1, 2]), but it returns them sorted.",
  """
assert dedupe([3,1,3,2,1]) == [3,1,2]
assert dedupe(["b","a","b"]) == ["b","a"]
assert dedupe([]) == []
assert dedupe([1,1,1]) == [1]
assert dedupe([5,4,3]) == [5,4,3]
""",
  """
def dedupe(items):
    seen = set()
    out = []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out
""")

F("F06", "make_adders",
  """def make_adders(n):
    adders = []
    for i in range(n):
        adders.append(lambda x: x + i)
    return adders
""",
  "make_adders(3) should return three functions that add 0, 1 and 2 to their argument, so [f(10) for f in make_adders(3)] should be [10, 11, 12], but all functions currently add the same number.",
  """
assert [f(10) for f in make_adders(3)] == [10, 11, 12]
assert make_adders(0) == []
assert [f(0) for f in make_adders(5)] == [0, 1, 2, 3, 4]
""",
  """
def make_adders(n):
    return [(lambda x, i=i: x + i) for i in range(n)]
""")

F("F07", "word_count",
  """def word_count(text):
    counts = {}
    for w in text.split():
        counts[w] = counts.get(w, 0) + 1
    return counts
""",
  "word_count should be case-insensitive and should strip punctuation from the start and end of each word (internal punctuation such as the apostrophe in \"don't\" stays). Words that become empty after stripping are ignored. Example: 'The cat. the Cat! A cat?' -> {'the': 2, 'cat': 3, 'a': 1}.",
  """
assert word_count("The cat. the Cat! A cat?") == {"the": 2, "cat": 3, "a": 1}
assert word_count("Hello, world") == {"hello": 1, "world": 1}
assert word_count("") == {}
assert word_count("don't stop") == {"don't": 1, "stop": 1}
assert word_count("-- ... !!") == {}
assert word_count('"Quoted" (words) here;') == {"quoted": 1, "words": 1, "here": 1}
""",
  """
import string
def word_count(text):
    counts = {}
    for w in text.split():
        w = w.strip(string.punctuation).lower()
        if w:
            counts[w] = counts.get(w, 0) + 1
    return counts
""")

F("F08", "retry",
  """import functools

def retry(times):
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for _ in range(times):
                try:
                    return fn(*args, **kwargs)
                except Exception:
                    pass
        return wrapper
    return deco
""",
  "The retry(times) decorator should call the function up to `times` times until it succeeds and return its result. If every attempt fails it must re-raise the exception from the last attempt instead of silently returning None.",
  """
calls = {"n": 0}
@retry(3)
def flaky():
    calls["n"] += 1
    if calls["n"] < 3:
        raise RuntimeError("boom")
    return "ok"
assert flaky() == "ok" and calls["n"] == 3
calls2 = {"n": 0}
@retry(2)
def always():
    calls2["n"] += 1
    raise ValueError("nope %d" % calls2["n"])
try:
    always()
except ValueError as e:
    assert str(e) == "nope 2"
else:
    raise AssertionError("did not raise")
assert calls2["n"] == 2
@retry(5)
def fine():
    return 42
assert fine() == 42
assert fine.__name__ == "fine"
""",
  """
import functools
def retry(times):
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            last = None
            for _ in range(times):
                try:
                    return fn(*args, **kwargs)
                except Exception as e:
                    last = e
            raise last
        return wrapper
    return deco
""")

F("F09", "parse_kv",
  """def parse_kv(s):
    result = {}
    for part in s.split(";"):
        k, v = part.split("=")
        result[k.strip()] = v.strip()
    return result
""",
  "parse_kv should parse 'key=value' pairs separated by semicolons into a dict. Split each pair on the FIRST '=' only (values may contain '='), strip whitespace around keys and values, and skip empty or whitespace-only parts (for example after a trailing ';'). A non-empty part with no '=' must raise ValueError.",
  """
assert parse_kv("a=1;b=2") == {"a": "1", "b": "2"}
assert parse_kv("a=1;b=x=y;") == {"a": "1", "b": "x=y"}
assert parse_kv(" k = v ; ") == {"k": "v"}
assert parse_kv("") == {}
assert parse_kv(";;") == {}
assert parse_kv("a=") == {"a": ""}
try:
    parse_kv("a=1;oops")
except ValueError:
    pass
else:
    raise AssertionError("no ValueError")
""",
  """
def parse_kv(s):
    result = {}
    for part in s.split(";"):
        if not part.strip():
            continue
        if "=" not in part:
            raise ValueError(part)
        k, v = part.split("=", 1)
        result[k.strip()] = v.strip()
    return result
""")

F("F10", "rotate_right",
  """def rotate_right(lst, k):
    return lst[-k:] + lst[:-k]
""",
  "rotate_right(lst, k) should return a NEW list rotated to the right by k positions; k may be larger than len(lst) (wrap around), zero, or negative (a negative k rotates to the left). An empty list returns []. The input list must not be modified.",
  """
assert rotate_right([1,2,3,4,5], 2) == [4,5,1,2,3]
assert rotate_right([1,2,3,4,5], 7) == [4,5,1,2,3]
assert rotate_right([1,2,3,4,5], -1) == [2,3,4,5,1]
assert rotate_right([1,2,3,4,5], 0) == [1,2,3,4,5]
assert rotate_right([1,2,3,4,5], 5) == [1,2,3,4,5]
assert rotate_right([], 3) == []
src = [1,2,3]
out = rotate_right(src, 0)
assert out == src and out is not src
assert rotate_right([1,2,3], -4) == [2,3,1]
""",
  """
def rotate_right(lst, k):
    if not lst:
        return []
    k %= len(lst)
    return lst[-k:] + lst[:-k] if k else list(lst)
""")

# ---------------------------------------------------------------- PREDICT (6)
P("P01", "mutable default",
  """def f(x, acc=[]):
    acc.append(x)
    return acc

print(f(1))
print(f(2))
print(f(3, []))
print(f(4))
""")
P("P02", "closures",
  """fs = [lambda: i for i in range(3)]
print([f() for f in fs])
gs = [lambda i=i: i for i in range(3)]
print([g() for g in gs])
""")
P("P03", "numbers",
  """print(0.1 + 0.2 == 0.3, round(2.5), round(3.5), -7 // 2, -7 % 3, 7 // -2)
""")
P("P04", "slicing",
  """s = "vibecoding"
print(s[::-3], s[2:-2], s.find("o"), s.count("i"), s[-4:])
""")
P("P05", "generator",
  """g = (x * x for x in range(4))
print(sum(g), sum(g), list(g))
""")
P("P06", "copy",
  """import copy
a = [[1, 2], [3]]
b = a.copy()
c = copy.deepcopy(a)
a[0].append(9)
a.append([4])
print(b, c, len(a))
""")

assert len(TASKS) == 30, len(TASKS)
