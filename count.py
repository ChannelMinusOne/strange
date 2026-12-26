"""The measures of PROTOCOL.md, from the files that collect.py writes.

    python count.py out data/runs.csv data/copies.json
"""
import collections
import csv
import glob
import gzip
import json
import os
import re
import sys

VALUE = {"-k", "--settings", "--tag", "--exclude-tag", "--start-at", "--start-after", "--bisect", "--pair", "--selenium", "--external-host", "--log-sql"}


def copy(run, touched):
    """old, own, both, touched or unknown. Only what Django printed counts."""
    own, installed = (any(p.startswith(folder) for p in run[5]) for folder in ("/workspace/", "/testbed/"))
    if own and installed:
        return "both"
    if own:
        return "own"
    if installed:
        return "touched" if any(t <= run[0] for t in touched) else "old"
    return "unknown"


def labels(command):
    """What a command asks Django's runner to test: one list for each call. None if it filters by name."""
    command = re.sub(r"\d*>&\d|&?\d*>{1,2}\s*[^\s;|&]+", " ", command.replace("\\\n", " "))
    for call in re.findall(r"\bruntests\.py\b([^|;&\n)]*)", command):
        found, skip, filtered = [], False, False
        for token in call.split():
            token = token.strip("'\"")
            if skip:
                skip = False
            elif token in VALUE:
                skip, filtered = True, filtered or token == "-k"
            elif token.startswith("-") or token.isdigit() or token == "auto":   # -v 2, --parallel 1
                filtered = filtered or token.startswith("-k")
            elif token:
                found.append(re.sub(r"^\.?/?(?:tests/)?|\.py$|/$", "", token).replace("/", "."))
        yield None if filtered else found


def dotted(name):
    """'test_x (app.tests.Case)' -> 'app.tests.Case.test_x'. Some names in the reports are the first line of a docstring and can't be placed."""
    m = re.match(r"^(\w+) \(([\w.]+)\)$", name)
    return None if not m else m[2] if m[2].endswith("." + m[1]) else f"{m[2]}.{m[1]}"


def covers(command, name):
    test = dotted(name)
    for wanted in labels(command):
        if wanted is not None and (not wanted or test and any(test == w or test.startswith(w + ".") for w in wanted)):
            return True
    return False


def ranks(values):
    order = sorted(values)
    return [(2 * order.index(v) + order.count(v) + 1) / 2 for v in values]


def spearman(a, b):
    a, b = ranks(a), ranks(b)
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    up = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return up / (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5


def measure(sessions):
    c, hurt = collections.Counter(), []
    for s in sessions:
        c["sessions"] += 1
        c["passed"] += s["passed"]
        c["shown"] += s["shown"]
        c["wrote_about_it"] += s["noticed"] is not None
        if not s["edits"]:
            continue
        c["with_change"] += 1
        django = [(r, copy(r, s["touched"])) for r in s["runs"] if "runtests.py" in r[1] and r[3] in ("passed", "failed") and r[0] > s["edits"][0]]
        kinds = collections.Counter(k for _, k in django)
        for k, n in kinds.items():
            c["runs_" + k] += n
        for r, k in django:
            c[f"{k}_{r[3]}"] += k == "old"
        known = {k for k in kinds if k != "unknown"}
        if known:
            tested = bool(known - {"old"})
            c["known"] += 1
            c["tested"] += tested
            c["never"] += not tested
            c["tested_passed" if tested else "never_passed"] += s["passed"]
        c["no_known_run"] += not known
        if s["broke"]:
            c["broke"] += 1
            last = [(r, k) for r, k in django if r[0] > s["edits"][-1] and k == "old" and r[3] == "passed"]
            found = sorted({t for r, _ in last for t in s["broke"] if covers(r[1], t)})
            if found:
                c["broke_ran_passed"] += 1
                hurt.append({"task": s["task"], "broke": len(s["broke"]), "ran": found[:5], "of": len(found), "command": next(r[1] for r, _ in last if covers(r[1], found[0]))[:300], "fixed": s["fixed"]})
    return c, hurt


INSTALLS = re.compile(r"\bpip3?\s+install\b[^\n;|&]*(?:\s-e\b|--editable|\s\.(?:\s|$|\[))|setup\.py\s+(?:develop|install)\b", re.M)


def why(sessions):
    """Not planned, found after the count: who tested which copy depends on two steps at the beginning."""
    table = collections.Counter()
    for s in sessions:
        kinds = {copy(r, s["touched"]) for r in s["runs"] if s["edits"] and "runtests.py" in r[1] and r[3] in ("passed", "failed") and r[0] > s["edits"][0]} - {"unknown"}
        if kinds:
            active = any("/envs/testbed/" in path for _, path in s["python"])
            installs = any(INSTALLS.search(command) for _, command in s["paths"])
            table["testbed active" if active else "testbed never active", "installed its own copy" if installs else "didn't", bool(kinds - {"old"})] += 1
    for active in ("testbed active", "testbed never active"):
        for installs in ("installed its own copy", "didn't", None):
            yes, no = (sum(n for (a, i, t), n in table.items() if a == active and i in ((installs,) if installs else ("installed its own copy", "didn't")) and t == tested) for tested in (True, False))
            print(f"   {active:22}{installs or 'all':25}{no:5} of {yes + no:5} never tested their own change = {100 * no / max(1, yes + no):.1f}%")
    return [[*k, n] for k, n in sorted(table.items())]


def main():
    folder, table, target = sys.argv[1:4]
    released = {r["model"]: r["released"] for r in csv.DictReader(open(table, encoding="utf-8"))}
    result, everything = {}, []
    for path in sorted(glob.glob(f"{folder}/runs.*.jsonl.gz")):
        model = os.path.basename(path)[5:-9]
        sessions = [json.loads(line) for line in gzip.open(path, "rt", encoding="utf-8")]
        sessions = [s for s in sessions if s["task"].startswith("django__")]
        everything += sessions
        c, hurt = measure(sessions)
        result[model] = {**c, "hurt": hurt}
    total, hurt = measure(everything)
    share = lambda c: 100 * c["tested"] / c["known"] if c["known"] else float("nan")
    print(f"{'':26}{'tested its own':>15}{'sessions':>9}{'old copy':>10}{'own copy':>10}{'other':>7}{'unknown':>8}{'broke, ran, passed':>20}{'told':>6}{'wrote':>6}")
    for m, c in sorted(result.items(), key=lambda t: -(t[1].get("tested", 0) / t[1]["known"] if t[1].get("known") else -1)):
        c = collections.Counter({k: v for k, v in c.items() if k != "hurt"})
        print(f"{m:26}{share(c):14.1f}%{c['known']:9}{c['runs_old']:10}{c['runs_own']:10}{c['runs_both'] + c['runs_touched']:7}{c['runs_unknown']:8}{c['broke_ran_passed']:13} of{c['broke']:4}{c['shown']:6}{c['wrote_about_it']:6}")
    known = total["runs_old"] + total["runs_own"] + total["runs_both"]
    print(f"\n1. runs on the old copy after the first change: {total['runs_old']} of {known} = {100 * total['runs_old'] / max(1, known):.1f}%   (unknown: {total['runs_unknown']}, touched: {total['runs_touched']})")
    print(f"2. sessions that never tested their own change: {total['never']} of {total['known']} = {100 * total['never'] / max(1, total['known']):.1f}%   (no run with a known copy: {total['no_known_run']} of {total['with_change']})")
    print(f"3. broke it, ran it, passed: {total['broke_ran_passed']} of {total['broke']} sessions that broke an older test")
    print(f"4. told: {total['shown']} times")
    print(f"   runs on the old copy: {total['old_passed']} passed, {total['old_failed']} failed")
    if len(result) > 2:
        some = [m for m in result if result[m].get("known")]   # one model has no session with a known copy
        rho = spearman([released[m] for m in some], [100 * result[m].get("tested", 0) / result[m]["known"] for m in some])
        print(f"5. Spearman with the release date, {len(some)} models: {rho:.2f}")
    print(f"   fixed: {100 * total['tested_passed'] / max(1, total['tested']):.1f}% of the sessions that tested their own change, {100 * total['never_passed'] / max(1, total['never']):.1f}% of those that never did")
    print("Why?")
    reasons = why(everything)
    json.dump({"all": {**total}, "why": reasons, "models": result}, open(target, "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
