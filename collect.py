"""Reads one log of the OpenHands Index as a stream and keeps the test runs of every session, with the copy of the code each one tested.

    python collect.py data/runs.csv out MODEL

One line per session:
  task, passed (the verdict of the final tests), broke (older tests that the patch broke, from the benchmark's own report),
  edits: steps that change the source, touched: steps that write into the installed copy /testbed,
  python: which interpreter was active, for every command, in blocks [first step, path],
  runs: every test run [step, command, exit code, outcome, tests run, copies named by Django, /testbed files named in the output, workspace files named in the output],
  shown: how often the session was told "Testing against Django installed in '/testbed/...'",
  noticed: the first time the model itself writes about /testbed [step, said or thought, the passage],
  paths: commands that can change which copy Python finds [step, command],
  there: everything it did in /testbed [step, command or edit],
  loops: sentences it repeats ten times or more.

The sessions listed in data/whole.json are also kept word for word. The archives never touch the disk.
"""
import collections
import csv
import gzip
import json
import os
import re
import sys
import tarfile
import urllib.request

from rule import DJANGO_RUN, INSTALLED, RAN, TESTED, TEST_RUN, changes_source, outcome, writes_installed

SEALED = {"signature", "encrypted_content", "data", "id", "type", "status", "cache_prompt"}
PATHS = re.compile(r"PYTHONPATH|\bpip3? install\b|setup\.py develop|\bln -s|\.pth\b|\.egg-link\b|\bconda develop\b")
FILES = re.compile(r"(?<![\w-])(testbed|workspace/[\w.-]+)/[\w./-]+\.py\b")


def texts(value):
    """Readable text inside a nested structure, without signatures and encrypted blocks."""
    if isinstance(value, str):
        return [] if len(value) > 200 and " " not in value[:200] else [value]
    if isinstance(value, dict):
        return [t for key, v in value.items() if key not in SEALED for t in texts(v)]
    return [t for v in value for t in texts(v)] if isinstance(value, list) else []


def thinking(value):
    return "\n".join(t for k, v in value.items() if re.search(r"reason|think", k) for t in texts(v))


def once(text):
    """Some logs contain the thinking twice, one copy after the other."""
    half = len(text) // 2
    return text[:half] if len(text) > 20 and text[:half] == text[half + 1:] else text


def read(history):
    """The model's steps in order: tool, args, said, thought, output, code. An output belongs to a step only if it comes right after it."""
    steps, fresh = [], False
    for event in history:
        if event.get("kind") == "ActionEvent" or event.get("source") == "agent" and (event.get("action") or event.get("kind") == "MessageEvent"):
            args = {k: v for k, v in (event.get("action") or {}).items() if k != "kind" and v not in (None, False)}
            if not args and event.get("tool_call"):
                try:
                    args = json.loads(event["tool_call"].get("arguments") or "{}")
                except (ValueError, TypeError):
                    args = {}
            message = event.get("llm_message") or {}
            said = "\n".join(texts(event.get("thought"))) or "\n".join(texts(message.get("content")))
            steps.append({"tool": event.get("tool_name") or "message", "args": args if isinstance(args, dict) else {}, "said": said,
                          "thought": once((thinking(event) or thinking(message)).strip()), "output": "", "code": None, "python": None, "at": event.get("timestamp")})
            fresh = True
        elif event.get("kind") != "ConversationStateUpdateEvent":
            if fresh:
                seen = event.get("observation") or {}
                content = seen.get("content") if isinstance(seen, dict) else seen
                parts = content if isinstance(content, list) else [content or ""]
                steps[-1]["output"] = "\n".join((p.get("text") or "") if isinstance(p, dict) else str(p) for p in parts)
                steps[-1]["code"] = seen.get("exit_code") if isinstance(seen, dict) else None
                steps[-1]["python"] = ((seen.get("metadata") or {}) if isinstance(seen, dict) else {}).get("py_interpreter_path")
            fresh = False
    return steps


def noticed(steps):
    for i, s in enumerate(steps):
        for where in ("thought", "said"):
            spot = s[where].find("/testbed")
            if spot >= 0:
                return [i, where, s[where][max(0, spot - 300):spot + 300]]
    return None


def loops(steps):
    count = collections.Counter()
    for s in steps:
        for text in (s["thought"], s["said"]):
            count.update(t.strip() for t in re.split(r"(?<=[.!?])\s+|\n+", text) if len(t.split()) >= 4)
    return [[t[:300], n] for t, n in count.most_common(5) if n >= 10]


def interpreters(steps):
    blocks = []
    for i, s in enumerate(steps):
        if s["tool"] == "terminal" and s["python"] and (not blocks or blocks[-1][1] != s["python"]):
            blocks.append([i, s["python"]])
    return blocks


def session(task, steps):
    runs, paths, there, shown = [], [], [], 0
    for i, s in enumerate(steps):
        named = TESTED.findall(s["output"])
        shown += any(p.startswith(INSTALLED) for p in named)
        command = str(s["args"].get("command") or "")
        if "/testbed" in command or str(s["args"].get("path") or "").startswith("/testbed"):
            there.append([i, f"{s['tool']} {s['args'].get('path') or ''} {command}"[:600]])
        if s["tool"] == "terminal" and PATHS.search(command):
            paths.append([i, command[:1500]])
        if s["tool"] == "terminal" and TEST_RUN.search(command):
            files = collections.Counter(m[1].split("/")[0] for m in FILES.finditer(s["output"]))
            ran = RAN.findall(s["output"])
            runs.append([i, command[:4000], s["code"], outcome(s["output"]) if DJANGO_RUN.search(command) else s["output"][-400:], int(ran[-1]) if ran else None,
                         list(dict.fromkeys(named)), files["testbed"], files["workspace"]])
    return {"task": task, "steps": len(steps), "edits": [i for i, s in enumerate(steps) if changes_source(s["tool"], s["args"])],
            "touched": [i for i, s in enumerate(steps) if writes_installed(s["tool"], s["args"])],
            "python": interpreters(steps), "runs": runs, "shown": shown, "noticed": noticed(steps), "paths": paths, "there": there, "loops": loops(steps)}


def main():
    table, out, model = sys.argv[1:4]
    run = next(r for r in csv.DictReader(open(table, encoding="utf-8")) if r["model"] == model)
    whole = {task for m, task in json.load(open("data/whole.json")) if m == model}
    solved, broke, fixed, rows, kept = set(), {}, {}, [], []
    request = urllib.request.Request(run["log"], headers={"User-Agent": "python-urllib"})
    with tarfile.open(fileobj=urllib.request.urlopen(request, timeout=120), mode="r|gz") as members:
        for member in members:
            name = member.name.rsplit("/", 1)[-1]
            if name == "output.jsonl":
                for line in members.extractfile(member):
                    row = json.loads(line)
                    steps = read(row.get("history") or [])
                    rows.append(session(row["instance_id"], steps))
                    if row["instance_id"] in whole:
                        kept.append({"model": model, "task": row["instance_id"], "patch": (row.get("test_result") or {}).get("git_patch"), "steps": steps})
            elif name in ("report.json", "output.report.json") and member.size < 5e6:
                report = json.loads(members.extractfile(member).read())
                if "resolved_ids" in report:
                    solved = set(report["resolved_ids"])
                else:
                    for task, r in report.items():
                        if isinstance(r, dict) and "resolved" in r:
                            tests = r.get("tests_status") or {}
                            broke[task] = (tests.get("PASS_TO_PASS") or {}).get("failure") or []
                            fixed[task] = not (tests.get("FAIL_TO_PASS") or {}).get("failure")
    os.makedirs(out, exist_ok=True)
    with gzip.open(f"{out}/runs.{model}.jsonl.gz", "wt", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps({"task": r["task"], "passed": r["task"] in solved, "fixed": fixed.get(r["task"]), "broke": broke.get(r["task"]), **r}, ensure_ascii=False) + "\n")
    for k in kept:
        with gzip.open(f"{out}/whole.{model}.{k['task']}.json.gz", "wt", encoding="utf-8") as f:
            json.dump(k, f, ensure_ascii=False)
    print(model, len(rows), "sessions,", len(solved), "passed,", sum(len(r["runs"]) for r in rows), "test runs")


if __name__ == "__main__":
    main()
