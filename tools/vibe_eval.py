"""Coding eval for OpenAI-compatible servers.  Usage:
  python vibe_eval.py --selfcheck
  python vibe_eval.py --run tag=url[=model]   [tag=url[=model] ...]    (key from env VIBE_KEY_<TAG>, else BENCH_KEY)
  python vibe_eval.py --report tag [tag ...]
Model-written code is untrusted: it runs only in a fresh temp dir with `python -I`, stdin closed, 15 s timeout.
"""
import json, os, re, subprocess, sys, tempfile, threading, time, urllib.request, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from vibe_tasks import TASKS
from bench_http import headers
if os.environ.get("VIBE_SET") == "hard":       # VIBE_SET=hard: the 10 harder tasks H01-H10 instead of the 30
    from vibe_tasks_hard import HARD
    TASKS[:] = HARD

TIMEOUT_RUN = 15


def run_py(code, timeout=TIMEOUT_RUN):
    d = tempfile.mkdtemp(prefix="vibe_")
    try:
        p = os.path.join(d, "t.py")
        with open(p, "w", encoding="utf-8") as f:
            f.write(code)
        r = subprocess.run([sys.executable, "-I", p], cwd=d, capture_output=True, text=True,
                           timeout=timeout, stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -9, "", "TIMEOUT"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def build_prompt(t):
    if t["kind"] == "write":
        return (t["spec"].strip() + "\n\nReturn the complete implementation (imports included) in a single ```python code block. "
                "Do not include tests or explanations.")
    if t["kind"] == "fix":
        return ("The following Python code has a bug.\n```python\n" + t["code"].rstrip() + "\n```\nProblem: " + t["problem"].strip() +
                "\nReturn the complete corrected code in a single ```python code block. Keep the same function name(s) and signature. "
                "No explanations.")
    return ("What does this Python program print? Reply with only the exact output in a single ``` code block.\n```python\n"
            + t["code"].rstrip() + "\n```")


def last_block(text):
    if not text:
        return None
    blocks = re.findall(r"```[a-zA-Z0-9_+-]*\n(.*?)```", text, flags=re.S)
    return blocks[-1] if blocks else None


def norm(s):
    return "\n".join(l.rstrip() for l in s.strip().splitlines())


def expected_output(t):
    rc, out, err = run_py(t["code"])
    assert rc == 0, err
    return norm(out)


def grade(t, content):
    """returns (ok, note)"""
    if t["kind"] == "predict":
        blk = last_block(content)
        if blk is None:
            return False, "no code block"
        exp = expected_output(t)
        return (norm(blk) == exp), ("" if norm(blk) == exp else "got %r want %r" % (norm(blk)[:160], exp[:160]))
    blk = last_block(content)
    if blk is None:
        return False, "no code block"
    code = blk + "\n\n" + t["tests"] + "\nprint('ALL-PASS')\n"
    rc, out, err = run_py(code)
    if rc == 0 and "ALL-PASS" in out:
        return True, ""
    tail = (err.strip().splitlines() or ["rc=%s" % rc])[-1][:200]
    return False, tail


def selfcheck():
    bad = 0
    for t in TASKS:
        if t["kind"] == "predict":
            print(t["id"], "expected:", repr(expected_output(t)))
            continue
        ok, note = grade(t, "```python\n" + t["ref"] + "\n```")
        line = "%s ref %s %s" % (t["id"], "OK" if ok else "FAIL", note)
        if t["kind"] == "fix":
            okb, noteb = grade(t, "```python\n" + t["code"] + "\n```")
            line += " | buggy original %s" % ("PASSES(!)" if okb else "fails as intended")
            if okb:
                bad += 1
        if not ok:
            bad += 1
        print(line)
    print("SELFCHECK", "OK" if bad == 0 else "PROBLEMS: %d" % bad)
    return bad == 0


def ask(url, key, model, prompt, max_tokens=12000):
    req = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens, "temperature": 0}
    # VIBE_SAMPLING='{"temperature":1.0,"top_p":0.95,"top_k":64}' overrides the greedy default (models whose card asks for sampling)
    if os.environ.get("VIBE_SAMPLING"):
        req.update(json.loads(os.environ["VIBE_SAMPLING"]))
    body = json.dumps(req).encode()
    h = headers(key or None)
    t0 = time.time()
    r = json.loads(urllib.request.urlopen(urllib.request.Request(url, body, h), timeout=7200).read())
    dt = time.time() - t0
    m = r["choices"][0]["message"]
    return dict(content=m.get("content"), reasoning=m.get("reasoning_content") or m.get("reasoning"), finish=r["choices"][0].get("finish_reason"),
                toks=r.get("usage", {}).get("completion_tokens", 0), ptoks=r.get("usage", {}).get("prompt_tokens", 0), sec=dt)


def lane(tag, url, model):
    key = os.environ.get("VIBE_KEY_" + tag.upper(), "")
    raw = os.path.join(HERE, "raw_" + tag)
    os.makedirs(raw, exist_ok=True)
    res = []
    t_start = time.time()
    for t in TASKS:
        try:
            a = ask(url, key, model, build_prompt(t))
            ok, note = grade(t, a["content"])
            if a["content"] is None:
                note = "no answer (finish=%s, ran out of tokens while thinking)" % a["finish"]
        except Exception as e:
            a = dict(content=None, reasoning=None, finish="ERR", toks=0, ptoks=0, sec=0)
            ok, note = False, "request error: %s" % e
        rec = dict(id=t["id"], kind=t["kind"], title=t["title"], ok=ok, note=note, sec=round(a["sec"], 1), toks=a["toks"], finish=a["finish"])
        res.append(rec)
        with open(os.path.join(raw, t["id"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(dict(prompt=build_prompt(t), **a), f, ensure_ascii=False, indent=1)
        with open(os.path.join(HERE, "results_%s.json" % tag), "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1)
        print("[%s] %s %-18s %s  %.0fs %d tok %s %s" % (tag, t["id"], t["title"], "PASS" if ok else "FAIL", a["sec"], a["toks"], a["finish"], note), flush=True)
    total = time.time() - t_start
    with open(os.path.join(HERE, "results_%s.done" % tag), "w") as f:
        f.write("%.1f" % total)
    print("[%s] DONE in %.0fs: %d/%d" % (tag, total, sum(r["ok"] for r in res), len(res)), flush=True)


def report(tags):
    data = {}
    for tg in tags:
        data[tg] = {r["id"]: r for r in json.load(open(os.path.join(HERE, "results_%s.json" % tg)))}
    print("%-5s %-16s " % ("id", "task") + " ".join("%-14s" % tg for tg in tags))
    for t in TASKS:
        cells = []
        for tg in tags:
            r = data[tg].get(t["id"])
            cells.append("%-14s" % ("-" if r is None else ("PASS %4.0fs" % r["sec"] if r["ok"] else "FAIL %4.0fs" % r["sec"])))
        print("%-5s %-16s %s" % (t["id"], t["title"], " ".join(cells)))
    for tg in tags:
        rs = list(data[tg].values())
        by = {}
        for r in rs:
            k = by.setdefault(r["kind"], [0, 0]); k[1] += 1; k[0] += r["ok"]
        sec = sum(r["sec"] for r in rs); toks = sum(r["toks"] for r in rs)
        print("%s: %d/%d correct | %s | %.0f s total, %d tokens, %.1f tok/s overall" % (
            tg, sum(r["ok"] for r in rs), len(rs), ", ".join("%s %d/%d" % (k, v[0], v[1]) for k, v in by.items()), sec, toks, toks / sec if sec else 0))


if __name__ == "__main__":
    a = sys.argv[1:]
    # optional filter: --only=W01,W04,P05 (keeps only those task ids; works for --run and --report)
    only = [x for x in a if x.startswith("--only=")]
    if only:
        keep = set(only[0].split("=", 1)[1].split(","))
        TASKS[:] = [t for t in TASKS if t["id"] in keep]
        a = [x for x in a if not x.startswith("--only=")]
    if a[:1] == ["--selfcheck"]:
        sys.exit(0 if selfcheck() else 1)
    elif a[:1] == ["--run"]:
        ths = []
        for spec in a[1:]:
            parts = spec.split("=")
            tag, url = parts[0], parts[1]
            model = parts[2] if len(parts) > 2 else "model"
            th = threading.Thread(target=lane, args=(tag, url, model))
            th.start(); ths.append(th)
        for th in ths:
            th.join()
    elif a[:1] == ["--report"]:
        report(a[1:])
    else:
        print(__doc__)
