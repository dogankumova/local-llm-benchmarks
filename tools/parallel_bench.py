# parallel_bench.py URL N [ROUNDS]: fire N identical decode requests at once, report each one's tok/s and the total.
import json, sys, threading, time, urllib.request
from bench_http import headers, MODEL

URL = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 2
ROUNDS = int(sys.argv[3]) if len(sys.argv) > 3 else 2
PROMPTS = [
    "Write a detailed Python module implementing a thread-safe LRU cache with TTL support, with docstrings and tests.",
    "Write a long, detailed essay about the history of the printing press and its effect on European society.",
]


def one(i, out):
    body = {"model": MODEL, "max_tokens": 1200, "temperature": 0.7, "stream": False,
            "messages": [{"role": "user", "content": PROMPTS[i % len(PROMPTS)]}],
            "reasoning_effort": "none", "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers=headers())
    t = time.time()
    r = json.load(urllib.request.urlopen(req, timeout=900))
    dt = time.time() - t
    out[i] = (r["usage"]["completion_tokens"], dt)


for rnd in range(1, ROUNDS + 1):
    out = {}
    ths = [threading.Thread(target=one, args=(i, out)) for i in range(N)]
    t0 = time.time()
    for th in ths:
        th.start()
    for th in ths:
        th.join()
    wall = time.time() - t0
    tot = sum(v[0] for v in out.values())
    for i in sorted(out):
        tok, dt = out[i]
        print(f"round {rnd} req {i + 1}: {tok} tokens in {dt:.1f} s = {tok / dt:.1f} tok/s")
    print(f"round {rnd} N={N}: total {tot} tokens in {wall:.1f} s = {tot / wall:.1f} tok/s aggregate")
