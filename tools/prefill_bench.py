"""Prefill bench: sends long unique prompts (max_tokens 1) and reads the server's own prompt-read time from the
engine log line returned by the caller (we time client-side too).  Usage: python prefill_bench.py URL [sizes...]"""
import json, os, random, sys, time, urllib.request
from bench_http import headers, MODEL

URL = sys.argv[1]
SIZES = [int(x) for x in sys.argv[2:]] or [8000, 32000]

WORDS = ("def class return import self value index result buffer parse token stream config handler request "
         "response cache layer expert matrix vector kernel thread queue status error retry timeout").split()


def make_prompt(n_tokens, seed):
    r = random.Random(seed)
    lines = []
    # ~1.3 tokens per word on average for this vocabulary; overshoot a bit and let the server report the real count
    for i in range(int(n_tokens / 9)):
        lines.append("%s_%d = %s(%s)" % (r.choice(WORDS), i, r.choice(WORDS), ", ".join(r.choice(WORDS) for _ in range(3))))
    return "nonce %d %f\n" % (seed, time.time()) + "\n".join(lines) + "\n\nReply with the single word OK."


def run(n):
    body = json.dumps({"model": MODEL, "messages": [{"role": "user", "content": make_prompt(n, random.randint(0, 10**9))}],
                       "max_tokens": 1, "temperature": 0}).encode()
    t0 = time.time()
    h = headers()
    r = json.loads(urllib.request.urlopen(urllib.request.Request(URL, body, h), timeout=3600).read())
    dt = time.time() - t0
    pt = r.get("usage", {}).get("prompt_tokens", 0)
    print("target %6d  prompt_tokens %6d  wall %7.2f s  %7.1f tok/s" % (n, pt, dt, pt / dt if dt else 0), flush=True)


if __name__ == "__main__":
    for n in SIZES:
        run(n)
