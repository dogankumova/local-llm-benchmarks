"""Concurrency bench: N simultaneous chat requests, each forced to generate MAXTOK tokens.
Usage: python concurrency_bench.py URL N [MAXTOK]   (env BENCH_KEY for an API key)
Prints per-request wall time, tokens, tok/s, and the aggregate tok/s over the whole window."""
import json, os, sys, threading, time, urllib.request
from bench_http import headers, MODEL

URL, N = sys.argv[1], int(sys.argv[2])
MAXTOK = int(sys.argv[3]) if len(sys.argv) > 3 else 800
PROMPTS = [
    "Write a Python LRU cache class with get/put, O(1) operations, type hints and docstrings. Then explain it step by step.",
    "Write a Python function that parses ISO-8601 durations like P3DT4H5M into seconds, with careful validation. Then explain it.",
    "Write a Python token-bucket rate limiter class that is thread safe, with docstrings. Then explain how it works.",
]


def one(i, out):
    body = {"model": MODEL, "messages": [{"role": "user", "content": PROMPTS[i % len(PROMPTS)] + " (run %d %f)" % (i, time.time())}],
            "max_tokens": MAXTOK, "temperature": 0}
    h = headers()
    t0 = time.time()
    r = json.loads(urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), h), timeout=3600).read())
    t1 = time.time()
    out[i] = (t0, t1, r.get("usage", {}).get("completion_tokens", 0))


out = {}
ths = [threading.Thread(target=one, args=(i, out)) for i in range(N)]
for t in ths:
    t.start()
for t in ths:
    t.join()
start = min(v[0] for v in out.values()); end = max(v[1] for v in out.values())
tot = 0
for i in sorted(out):
    t0, t1, n = out[i]; tot += n
    print("req %d: %5d tok in %6.1f s = %5.1f tok/s (finished at +%.1f s)" % (i, n, t1 - t0, n / (t1 - t0), t1 - start))
print("N=%d aggregate: %d tok in %.1f s = %.1f tok/s" % (N, tot, end - start, tot / (end - start)))
