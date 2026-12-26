"""Measure 8: the sessions of measure 3 once more, in the official images. Every command runs twice, on the copy
the model was testing and on the copy it had changed.

    python reproduce/again.py 0 12 out     (the first of twelve parts)
"""
import collections
import concurrent.futures
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from count import dotted
from rule import TESTED, outcome


def once_more(job):
    number, s, image, out = job
    folder, results = (os.path.abspath(f"{out}/{number}/{k}") for k in ("job", "out"))
    for f in (folder, results):
        os.makedirs(f, exist_ok=True)
    names = [n for n in map(dotted, s["broken"]) if n]
    for name, text in (("command.sh", s["command"] + "\n"), ("patch.diff", s["patch"].rstrip("\n") + "\n"), ("tests.txt", " ".join(names))):
        with open(f"{folder}/{name}", "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    start = "" if "tests/runtests.py" in s["command"] else "/tests"
    subprocess.run(["docker", "run", "--rm", "--network", "none", "-e", f"FROM={start}", "-v", f"{folder}:/job:ro", "-v", f"{results}:/out",
                    "-v", f"{HERE}/again.sh:/again.sh:ro", image, "bash", "/again.sh"], timeout=3000)
    row = {"model": s["model"], "task": s["task"], "step": s["step"], "tests": names, "unnamed": len(s["broken"]) - len(names)}
    for file in sorted(os.listdir(results)):
        text = open(f"{results}/{file}", encoding="utf-8", errors="replace").read()
        failed = sorted(set(re.findall(r"^(?:FAIL|ERROR): (.+)$", text, re.M)))
        row[file[:-4]] = {"copy": sorted(set(TESTED.findall(text))), "ended": outcome(text), "failed": failed[:40], "last": text[-300:]}
    return row


def main():
    part, parts, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    bugs = collections.defaultdict(list)
    for s in json.load(open(f"{HERE}/again.json", encoding="utf-8")):
        bugs[s["task"]].append(s)
    load, mine = [0] * parts, []
    for bug, sessions in sorted(bugs.items(), key=lambda b: (-len(b[1]), b[0])):
        lightest = load.index(min(load))
        load[lightest] += len(sessions) + 1
        if lightest == part:
            mine.append(bug)
    rows = []
    for bug in mine:
        image = f"swebench/sweb.eval.x86_64.{bug.replace('__', '_1776_')}:latest"
        subprocess.run(["docker", "pull", "-q", image], check=True)
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            rows += pool.map(once_more, [(f"{bug}-{i}", s, image, out) for i, s in enumerate(bugs[bug])])
        subprocess.run(["docker", "rmi", "-f", image], capture_output=True)
    with open(f"again.{part}.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1)
    for r in rows:
        print(r["model"], r["task"], *(f"{k}: {r[k]['ended']}" for k in ("broken.clean", "broken.installed", "broken.own", "command.installed", "command.own") if k in r), sep=" | ")


if __name__ == "__main__":
    main()
