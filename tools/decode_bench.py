"""Decode speed: same prompts, temperature 0, client-side tok/s (completion_tokens / wall).  Usage: python decode_bench.py URL [runs]"""
import json, os, sys, time, urllib.request
# optional env: BENCH_KEY, BENCH_MODEL (see bench_http.py)
from bench_http import headers, MODEL
HDR = headers()

URL = sys.argv[1]
RUNS = int(sys.argv[2]) if len(sys.argv) > 2 else 2
PROMPTS = [
    "Write a Python module that implements a thread-safe LRU cache with TTL support, with docstrings. Code only.",
    "Explain step by step how a B-tree insertion with node splitting works, in about 400 words.",
]
for run in range(RUNS):
    for i, p in enumerate(PROMPTS):
        body = json.dumps({"model": MODEL, "messages": [{"role": "user", "content": p}], "max_tokens": 1200,
                           "temperature": 0}).encode()
        t0 = time.time()
        r = json.loads(urllib.request.urlopen(urllib.request.Request(URL, body, HDR),
                                              timeout=1800).read())
        dt = time.time() - t0
        n = r.get("usage", {}).get("completion_tokens", 0)
        print("run %d prompt %d: %d tokens in %.1f s = %.1f tok/s" % (run + 1, i + 1, n, dt, n / dt if dt else 0), flush=True)
