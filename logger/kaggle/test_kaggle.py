"""python test_kaggle.py    the Kaggle runner against a pretend Kaggle: what is sent, what never is, and every refusal"""
import json, os, pathlib, subprocess, sys, tarfile, tempfile
import kaggle_run as K
T = pathlib.Path(tempfile.mkdtemp()); K.HOME = T / "home"; K.U = "ann"; K.time.sleep = lambda s: None; said = []; OK = "Kernel version 1 successfully pushed."; answer = {"kernels push": OK}


def sh(*a):
    said.append(a); key = " ".join(a[1:3]); out = answer.get(key, "")
    if key == "kernels output" and not out: (pathlib.Path(a[5]) / "exit.txt").write_text(answer["code"]); (pathlib.Path(a[5]) / "run.log").write_text("hello\n")
    if key == "datasets status": out = out or "ready"
    return subprocess.CompletedProcess(a, answer.get(key + " fails", 0), out, "")
K.sh = sh


def stops(f, word):
    try: f()
    except SystemExit as e: assert word in str(e.code), e.code; return
    raise AssertionError("not refused: " + word)


r = T / "repo"; r.mkdir()
secret = [".env", ".env.local", "deploy.pem", "a.key", "id_rsa", "kaggle.json", "conf/secrets.yml", ".npmrc", "credentials.json"]; fine = ["app.py", ".env.example", "keyboard.py", "conf/keys.md", "id_rsa.md"]
for f in secret + fine: (r / f).parent.mkdir(exist_ok=True); (r / f).write_text("x")
def sent(): return sorted(tarfile.open(K.HOME / "ds/job/src.bin").getnames())
K.push("job", str(r), "echo 'a \"b\"'"); assert sent() == sorted(fine), sent()                                               # without git
subprocess.run(["git", "init", "-q", str(r)], check=True); subprocess.run(["git", "-C", str(r), "add", "-f", "app.py", ".env"], check=True)
K.push("job", str(r), "make"); assert sent() == ["app.py"], sent()                                                           # with git: only what it tracks, and still no key
m = json.loads((K.HOME / "k/job/kernel-metadata.json").read_text()); assert m["is_private"] is True and m["id"] == "ann/plus-cpu-job" and m["enable_gpu"] is False and m["dataset_sources"] == ["ann/plus-src-job"], m
assert not any("--public" in a for a in said)
(r / "übung ł.py").write_text("x"); (r / "weg.py").write_text("x"); subprocess.run(["git", "-C", str(r), "add", "übung ł.py", "weg.py"], check=True); (r / "weg.py").unlink(); (K.HOME / "out/job").mkdir(parents=True); (K.HOME / "out/job/exit.txt").write_text("0")
K.push("job", str(r), "echo é ł"); assert sent() == ["app.py", "übung ł.py"], sent(); assert "echo é ł" in (K.HOME / "k/job/run.py").read_text(encoding="utf-8") and not (K.HOME / "out/job").exists()      # any letters; the answer of an older run is gone
subprocess.run(["git", "-C", str(r), "rm", "-q", "--cached", "-f", "übung ł.py", "weg.py"], check=True)
me = lambda *a: subprocess.run([sys.executable, K.__file__, *a], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "KAGGLE_USERNAME": "nobody-at-all", "PYTHONIOENCODING": "utf-8"}).stderr
for a in (["push", "n", str(r), "python", "test.py"], ["push", "n", str(r), "python test.py", "--limt", "90"], ["push", "n", str(r), "x", "--limit", "5", "more"], ["status", "n", "x"]): assert "not understood" in me(*a), a
stops(lambda: K.push("job", str(T / "none"), "x"), "there is no folder")
(T / "empty").mkdir(); stops(lambda: K.push("job", str(T / "empty"), "x"), "nothing to send"); stops(lambda: K.push("Bad Name", str(r), "x"), "small letters")
answer["kernels list"] = "ref title\n" + "\n".join(f"ann/plus-cpu-j{n} x" for n in range(5)); answer["kernels status"] = 'has status "running"'
stops(lambda: K.push("job", str(r), "x"), "Push again"); answer["kernels list"] = ""
answer["datasets version fails"] = answer["datasets create fails"] = 1; stops(lambda: K.push("job", str(r), "x"), "refused the files"); del answer["datasets version fails"], answer["datasets create fails"]
answer["kernels push fails"] = 1; stops(lambda: K.push("job", str(r), "x"), "did not start"); del answer["kernels push fails"]
answer["kernels push"] = "Kernel push error: no"; stops(lambda: K.push("job", str(r), "x"), "did not start"); answer["kernels push"] = OK
K.push("error-x", str(r), "x", limit=7); body = (K.HOME / "k/error-x/run.py").read_text(); assert "if 7: t = threading.Timer(7 * 60, end)" in body; assert "if 0: t" in (K.HOME / "k/job/run.py").read_text()      # a name with the word error in it is only a name
answer["kernels status"] = 'ann/plus-cpu-error-x has status "KernelWorkerStatus.RUNNING"'; assert K.word("x") == "running"; answer["kernels status"] = 'has status "KernelWorkerStatus.COMPLETE"'
for code in ("0", "3", "124"):
    answer["code"] = code
    try: K.wait("job")
    except SystemExit as e: assert e.code == int(code), e.code
import time
K.push("job", str(r), "x", True, 0, True); f = K.HOME / "k/job/or-cpu"; meta = lambda: json.loads((K.HOME / "k/job/kernel-metadata.json").read_text())["enable_gpu"]; assert f.exists() and meta() is True
answer["kernels status"] = 'has status "queued"'; assert not K.without_card("job", True) and meta() is True      # 5 minutes are not over
old = time.time() - 301; os.utime(f, (old, old)); assert not K.without_card("job", False) and meta() is True       # it runs already
answer["kernels list"] = "ref title\n" + "\n".join(f"ann/plus-cpu-j{n} x" for n in range(5)); assert not K.without_card("job", True) and meta() is True; answer["kernels list"] = ""      # no place free
answer["kernels delete fails"] = 1; assert not K.without_card("job", True) and meta() is True and f.exists(); del answer["kernels delete fails"]      # not taken back: never two at once
said.clear(); assert K.without_card("job", True) and meta() is False and not f.exists() and [a[2] for a in said if a[2] in ("delete", "push")] == ["delete", "push"], said
assert not K.without_card("job", True); K.push("job", str(r), "x", True); assert not f.exists()                    # once only; and plain --gpu waits for its card
answer["kernels status"] = "404"; stops(lambda: K.wait("job"), "LOST")
os.environ.pop("KAGGLE_USERNAME", None); K.shutil.which = lambda n: "kaggle"; answer["config view"] = "- username: None"; stops(K.user, "Not signed in"); answer["config view"] = "- username: ann\n- path: None"; assert K.user() == "ann"
K.shutil.which = lambda n: None; stops(K.user, "pip install kaggle")
assert subprocess.run([sys.executable, K.__file__], capture_output=True, text=True).returncode == 1
print("ok")
