"""Long-context check: hide three codes (start, middle, end) in filler text and ask for all of them.

    py needle_bench.py URL target_tokens [target_tokens ...]

A model that really read the whole prompt finds all three. A server that silently truncates the prompt
loses the start (or the middle). Prints prompt_tokens, wall time, read speed and which codes came back.
"""
import json, random, sys, time, urllib.request
from bench_http import headers, MODEL

URL = sys.argv[1]
SIZES = [int(x) for x in sys.argv[2:]]
random.seed(7)
WORDS = ("river mountain ledger copper window harbor violet engine garden silver market thunder lantern "
         "orchard canvas meadow falcon pepper granite velvet compass marble tunnel candle saddle meteor "
         "beacon walnut quarry spindle anchor ribbon cobalt prairie timber glacier").split()


def filler(n_tokens):
    # ~1.3 tokens per word for this vocabulary; numbered sentences keep the text from being a pure repeat
    out, i = [], 0
    while len(out) < int(n_tokens / 1.3):
        i += 1
        out += ["Record", str(i) + ":"] + random.sample(WORDS, 9) + ["."]
    return " ".join(out)


for n in SIZES:
    codes = ["ALPHA-%04d" % random.randint(1000, 9999), "BRAVO-%04d" % random.randint(1000, 9999),
             "CHARLIE-%04d" % random.randint(1000, 9999)]
    third = n // 3
    text = ("The first secret code is %s.\n" % codes[0] + filler(third) +
            "\nThe second secret code is %s.\n" % codes[1] + filler(third) +
            "\nThe third secret code is %s.\n" % codes[2] + filler(max(0, n - 2 * third - 200)))
    q = text + "\n\nQuestion: list the first, second and third secret codes from the text above, nothing else."
    body = json.dumps({"model": MODEL, "messages": [{"role": "user", "content": q}], "max_tokens": 2000,
                       "temperature": 0}).encode()
    t0 = time.time()
    try:
        r = json.loads(urllib.request.urlopen(urllib.request.Request(URL, body, headers()),
                                              timeout=7200).read())
    except Exception as e:
        print("target %8d  FAILED after %.0f s: %s" % (n, time.time() - t0, e), flush=True)
        continue
    dt = time.time() - t0
    msg = r["choices"][0]["message"]
    ans = (msg.get("content") or "") + " " + (msg.get("reasoning_content") or "")
    pt = r.get("usage", {}).get("prompt_tokens", 0)
    found = [c for c in codes if c in ans]
    print("target %8d  prompt_tokens %8d  wall %8.1f s  %7.1f tok/s  found %d/3 %s  finish %s" % (
        n, pt, dt, pt / dt if dt else 0, len(found), "".join("SMC"[i] if codes[i] in ans else "-" for i in range(3)),
        r["choices"][0].get("finish_reason")), flush=True)
