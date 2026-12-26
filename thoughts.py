"""Cuts the story out of the full session: from the moment GLM-5 runs the test that shouldn't pass to the end. Word for word.

    python thoughts.py out/whole.GLM-5.django__django-15315.json.gz data/thoughts.json
"""
import gzip
import json
import sys
from datetime import datetime

LONG = 1400   # outputs are shortened in the middle, thoughts never


def main():
    steps = json.load(gzip.open(sys.argv[1], "rt", encoding="utf-8"))["steps"]
    clock = [datetime.fromisoformat(s["at"]) for s in steps]
    start = next(i for i, s in enumerate(steps) if s["said"].startswith("I see the issue. The test expects different hashes"))
    story = []
    for i in range(start, len(steps)):
        s = steps[i]
        args, out = s["args"], s["output"].strip("\n")
        if len(out) > LONG:
            out = out[:LONG // 2] + f"\n[… {len(out) - LONG:,} characters left out here …]\n" + out[-LONG // 2:]
        did = args.get("command") or "" if s["tool"] == "terminal" else args.get("thought") or "" if s["tool"] == "think" else args.get("message") or "" if s["tool"] == "finish" else ""
        story.append({"at": round((clock[i] - clock[start]).total_seconds(), 1), "tool": s["tool"], "thought": s["thought"], "said": "" if s["tool"] == "finish" else s["said"], "did": did, "output": out if s["tool"] == "terminal" else ""})
    text = " ".join(s["thought"] for s in story)
    print(len(story), "steps,", len(text.split()), "words,", text.count("which is strange"), "times strange,", story[-1]["at"], "seconds;", sum("installed in '/testbed" in s["output"] for s in story), "times the answer")
    json.dump({"bug": "django__django-15315", "model": "GLM-5", "began": steps[0]["at"], "fixed": steps[26]["at"], "from": steps[start]["at"], "steps": story}, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
