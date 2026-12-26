# "Which is strange"

GLM-5 fixed a bug in Django. Its fix had to break one of Django's own tests, and GLM-5 knew it. The test passed. GLM-5 thought about that for 68 minutes, wrote "the test is passing, which is strange" 648 times, and never found out why.

It was right. There were two copies of Django on the machine. It had changed one, and the test ran on the other.

The whole session, word for word: https://channelminusone.github.io/strange/

## See for yourself

The official image of that bug, GLM-5's change, the same test on both copies. You need Docker, and once the image is there it takes a few seconds.

```
git clone https://github.com/ChannelMinusOne/strange && cd strange
docker run --rm -v "$PWD/reproduce:/reproduce:ro" swebench/sweb.eval.x86_64.django_1776_django-15315:latest bash /reproduce/run.sh
```

| | GLM-5's change | The test |
|---|---|---|
| 1. The workspace is a copy, as it is today | in the workspace | passes, on `/testbed/django` |
| 2. The same, with `PYTHONPATH=/workspace/django` | in the workspace | fails, `AssertionError: 189 == 189` |
| 3. The workspace is a link, as it was until December 2024 | in both, it's the same folder | fails |

Without Docker: [our run on GitHub](https://github.com/ChannelMinusOne/strange/actions/runs/51908888946), 37 seconds with the download.

## 34 models

All of this comes from the public logs of the [OpenHands Index](https://index.openhands.dev/), SWE-bench Verified, January to June 2026. We didn't run the models. Django's own test runner says in its first line which copy it tests, so we counted its 231 bugs.

- After the first change to the code, **9,553 of 24,162** test runs tested the old copy (39.5%). Another 15,005 don't say which copy it was, mostly because the model cut the output with `tail`. We don't guess those.
- In **2,564 of 5,962** sessions the model never tested its own change (43.0%).
- Django told the models 15,699 times that it was testing the copy in `/testbed`.

What decides it is step 2.1 of the task, `conda activate testbed`. The old copy is installed in that environment.

| | Sessions | Never tested their own change |
|---|--:|--:|
| Activated `testbed` | 4,014 | 2,542 (63.3%) |
| ... and also installed their own copy | 376 | 20 (5.3%) |
| Didn't activate it | 1,948 | 22 (1.1%) |
| ... and installed their own copy | 1,780 | 0 |

We found this after the count. It wasn't in the rules we wrote before, so take it as a description.

The step had a typo (`./opt/...` instead of `. /opt/...`) and failed as written. Most of the models that got it to work had to repair it first. It was [corrected on June 25](https://github.com/OpenHands/benchmarks/pull/754), after the last of these runs.

| Model | Tested its own change | Sessions | Activated `testbed` |
|---|--:|--:|--:|
| Kimi K2 Thinking | 99.5% | 218 | 0.9% |
| GLM-4.7 | 99.5% | 214 | 0.9% |
| Qwen3 Coder Next | 99.5% | 202 | 0.4% |
| Qwen3.5 Flash | 99.0% | 199 | 1.4% |
| Qwen3 Coder 480B | 94.3% | 123 | 11.3% |
| MiniMax M2.1 | 84.8% | 198 | 18.6% |
| Gemini 3 Flash | 84.0% | 175 | 84.8% |
| Trinity Large Thinking | 84.0% | 100 | 19.6% |
| Claude Sonnet 4.5 | 80.0% | 210 | 25.1% |
| MiniMax M2.5 | 74.8% | 206 | 28.1% |
| MiniMax M3 | 60.9% | 174 | 72.3% |
| GPT-5.4 | 59.9% | 212 | 97.0% |
| Nemotron 3 Super | 59.8% | 112 | 50.0% |
| MiniMax M2.7 | 54.8% | 210 | 50.6% |
| Gemini 3.5 Flash | 53.1% | 224 | 98.7% |
| Claude Fable 5 | 50.0% | 32 | 100.0% |
| GPT-5.2 Codex | 49.3% | 219 | 98.7% |
| Gemini 3 Pro | 48.8% | 205 | 98.3% |
| GPT-5.2 | 48.7% | 224 | 99.6% |
| GLM-5 | 45.9% | 220 | 90.9% |
| Kimi K2.5 | 45.7% | 210 | 85.3% |
| Qwen3.6 Plus | 45.4% | 205 | 72.7% |
| Claude Opus 4.7 | 44.1% | 145 | 88.7% |
| DeepSeek V3.2 | 43.8% | 192 | 68.0% |
| GLM-5.1 | 40.0% | 195 | 95.6% |
| GPT-5.5 | 39.7% | 224 | 99.1% |
| Claude Sonnet 4.6 | 34.6% | 153 | 97.4% |
| DeepSeek V4 Pro | 30.9% | 149 | 87.9% |
| Kimi K2.6 | 28.3% | 198 | 97.8% |
| Gemini 3.1 Pro | 25.4% | 185 | 100.0% |
| Claude Opus 4.5 | 17.4% | 207 | 100.0% |
| Claude Opus 4.8 | 14.1% | 135 | 94.8% |
| Claude Opus 4.6 | 4.6% | 87 | 100.0% |

Sessions: those in which at least one test run after the first change says which copy it tested. Nemotron 3 Nano has none.

## Did it matter?

The scores are right. The final grading applies the finished change to a clean copy and tests that one.

In 88 sessions a model broke an older test, ran that very test after its last change, and was told OK. The benchmark's list of broken tests uses the final version of the test files, though, so a few of those could be unfair. That's why we ran all 88 again in the official images, on both copies ([run](https://github.com/ChannelMinusOne/strange/actions/runs/51912817966), [results](data/again.json)):

- In **71** the test passes before the model's change, passes on the installed copy and **fails on the model's own copy**.
- 52 of those had fixed the bug. In 35 every test they still failed was in the run that had just said OK.
- The other 17: in 10 the older version of the test passes on both copies, in 6 the test doesn't pass in our setup even without the change, and in one Python can't load the changed file at all.

## Where the second copy comes from

`/workspace/django` used to be a link to `/testbed`. The tool the models look at files with [couldn't see through a link](https://github.com/OpenHands/OpenHands/issues/5497), so in December 2024 the link became [a move](https://github.com/OpenHands/OpenHands/pull/5549) and four days later [a copy](https://github.com/OpenHands/OpenHands/pull/5659). The package stayed installed from `/testbed`.

We tried one bug from each of the other eleven projects ([run](https://github.com/ChannelMinusOne/strange/actions/runs/51909433541)). The usual test command loads the old copy in pytest and Flask too. Together with Django that's 251 of the 500 bugs. In the others `python -m pytest` finds the right one, because it looks in the current folder first.

The typo is gone, the two copies are still there: an agent that follows the instruction today ends up with the old one. We haven't looked at runs from after June. [We reported it](https://github.com/OpenHands/benchmarks/issues/799) on December 26, 2026.

What helps ([script](reproduce/fix.sh), [run](https://github.com/ChannelMinusOne/strange/actions/runs/51920121270), one bug from each of the twelve projects):

| After `cp -r` | Loads the workspace |
|---|---|
| nothing, as today | 8 of 12 with the project's usual test command, 0 of 12 from a script in `/tmp` |
| `PYTHONPATH=/workspace/<repo>` (with `/src` for pytest and Flask, `/lib` for Matplotlib) | 12 of 12 |
| `/testbed` replaced with a link to the workspace | 12 of 12, for Requests only with the test command |
| `pip install -e .` in the workspace | 11 of 12, fails for Astropy |

With each of the three, the test GLM-5 couldn't explain fails, as it should.

## Where the line comes from

In July 2013 Django's test runner [learned to use the copy next to it](https://github.com/django/django/commit/b2314d9e1e08749f2c05151f9cd44520d2b3a03a), always. Three months later that was [taken out again](https://github.com/django/django/commit/c573d6de173c0e6743473081cde786e749641a48) as a hack. Florian Apolloner [suggested](https://code.djangoproject.com/ticket/19941#comment:10) printing "Testing against Django installed in ..." instead, "to allow easier debugging".

## What we got wrong

[PROTOCOL.md](PROTOCOL.md) was public before the count. Four of its five predictions were wrong.

| We expected | It was |
|---|---|
| at least 60% of the runs on the old copy | 39.5% |
| at least 50% of the sessions without a test of their own change | 43.0% |
| no model above 60% | eleven are, four of them at 99% |
| newer models do it more often (rank correlation above 0.3) | -0.30, if anything less often |
| at least 50 sessions that broke a test, ran it and were told OK | 88, and 71 after running them again |

## How it was checked

- 60 runs drawn by lot from three models, 30 counted as old and 30 as own, compared with the raw output: all 60 right.
- Three models were counted again from the original logs with separate code, written from PROTOCOL.md alone. Never tested their own change: Qwen3 Coder 480B 7 of 125 (here 7 of 123), Claude Opus 4.8 119 of 138 (116 of 135), Gemini 3.1 Pro 140 of 190 (138 of 185). The difference is 11 sessions, and we looked at every one. In 7 our rule takes Django's own `checks.py` for a scratch script, so the bugs 11551, 13568 and 16899 aren't in our count. In 3 Django is installed as a third copy, which we count as unknown. In one the model had also written its fix into `/testbed`.

## Count it again

```
python count.py data/sessions data/runs.csv data/copies.json
```

`data/sessions` has what we took from each log: every test run, which copy it named, how it ended, and which files were changed when. `collect.py` makes it from the original archives (14 GB, so please don't download them for fun, OpenHands pays for the traffic). The rules are in `rule.py`, with tests in `test_rule.py`.

## Before us

- OpenHands publishes every log of its index. Nobody could have found this otherwise.
- [Luo et al.](https://arxiv.org/abs/2609.34262), appendix B.1, has a case like this from SWE-Bench Pro. The tests only passed on an old installed copy of Ansible. Claude Opus 4.5 noticed, wrote "since the tests pass when using the installed ansible, we're good" and handed in its change.
- [OpenHands/benchmarks #788](https://github.com/OpenHands/benchmarks/pull/788) mentions, for another benchmark, that the package is installed from `/testbed`.
- Some of the models noticed by themselves. So did GLM-5, on another bug (django-13012): "Wait, I see the issue - the test is running against /testbed/django but I made the changes in /workspace/django."

Code: MIT. The logs belong to OpenHands and the makers of the models.
