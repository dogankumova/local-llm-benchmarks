"""Grade one answer file against one hard-10 (or standard) task.

    python grade_one.py TASK_ID ANSWER_FILE [--set hard|std]

Write/fix: runs the answer file plus the task's tests (10 s limit). Predict: compares the file's text with the expected output.
"""
import os, subprocess, sys, tempfile

args = [a for a in sys.argv[1:] if not a.startswith("--set")]
if "--set" in " ".join(sys.argv) and "std" in " ".join(sys.argv):
    os.environ.pop("VIBE_SET", None)
else:
    os.environ["VIBE_SET"] = "hard"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vibe_eval as ve  # noqa: E402

tid, path = args[0], args[1]
t = [x for x in ve.TASKS if x["id"] == tid][0]
ans = open(path, encoding="utf-8").read()
if t["kind"] == "predict":
    exp = ve.expected_output(t)
    ok = ve.norm(ans) == ve.norm(exp)
    print("%s %s" % (tid, "PASS" if ok else "FAIL"))
    if not ok:
        print("expected:\n" + exp + "\ngot:\n" + ans)
    sys.exit(0 if ok else 1)
with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
    f.write(ans + "\n\n" + t["tests"] + "\nprint('ALL TESTS PASSED')\n")
try:
    r = subprocess.run([sys.executable, f.name], capture_output=True, text=True, timeout=10)
    ok = r.returncode == 0
    print("%s %s" % (tid, "PASS" if ok else "FAIL"))
    if not ok:
        print((r.stderr or r.stdout)[-1500:])
except subprocess.TimeoutExpired:
    ok = False
    print("%s FAIL (TIMEOUT, over 10 s)" % tid)
os.unlink(f.name)
sys.exit(0 if ok else 1)
