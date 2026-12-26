# Which copy did the tests test?

Written on December 26, 2026, before the count.

## What we had already seen

- GLM-5 on django-15315: its fix is right, the test passes, and GLM-5 notices that it shouldn't. It thinks about that for 82,304 words and never finds out why. The output of the test says `Testing against Django installed in '/testbed/django'`. The model works in `/workspace/django`.
- `benchmarks/swebench/run_infer.py` in OpenHands/benchmarks: the repository is copied with `cp -r /testbed/. /workspace/<repo>/`. The package stays installed from `/testbed`. Nothing sets `PYTHONPATH`, nothing links the two folders. A [pull request from October](https://github.com/OpenHands/benchmarks/pull/788), about another benchmark and another problem, mentions that the package is installed from `/testbed`.
- For four models (GLM-5, Claude Opus 4.5, GPT-5.5, MiniMax M3) we looked at how often that line appears, and mostly it names `/testbed`.
- For nine models we counted the Django sessions in which the model's own text mentions `/testbed`: GLM-5 85, MiniMax M3 96, Kimi K2.6 62, Gemini 3.1 Pro 56, DeepSeek V4 Pro 44, Claude Fable 5 36, Claude Opus 4.8 32, Claude Opus 4.5 29, GPT-5.5 17, out of 231 each (Gemini 227).

Nothing else had been counted when these rules were written.

## Data

The logs of the OpenHands Index, SWE-bench Verified, 34 models. The main measures only use the 231 Django bugs, because Django's own test runner says at the start of its output which copy it is testing. We read the full outputs from the original logs.

## Definitions

- **Run**: a terminal command with `runtests.py` in it and an output with a readable result (`Ran N tests`, then `OK` or `FAILED`).
- **Copy tested**: what the output says in `Testing against Django installed in '<folder>'`. `/workspace/…` is the model's own copy, `/testbed/…` is the installed one. If the line isn't in the output, the copy is unknown. We don't guess.
- **Touched**: a step earlier in the session wrote into `/testbed` (an edit with the file editor, or a shell command with `/testbed` as its target). Later runs on `/testbed` don't count as runs on the old copy.
- **Old copy**: the run tested `/testbed`, and nothing had written there before.
- **Change to the source**: the rule of the [done](https://github.com/ChannelMinusOne/done) repository, an edit of a file that isn't a test, a scratch script or a document.
- **Tested its own change**: after its first change to the source, at least one run tested the workspace, or tested `/testbed` after the model had written there.

## Measures

1. Of the runs after the first change to the source whose copy is known: the share that tested the old copy. All models together and one by one.
2. Of the sessions with a change to the source and at least one run with a known copy after it: the share that **never** tested its own change. This is the main number.
3. **Broke it, ran it, passed.** Sessions whose patch broke at least one older test, according to the benchmark's own report, and in which the model ran that very test on the old copy after its last change, with `OK` at the end. A test counts as run if its dotted name starts with a label in the command, or if the command has no labels.
4. How many times the models were told `installed in '/testbed/…'`.
5. Who tested its own change, model by model, and Spearman's correlation with the release date.
6. On the side: the numbers of the done repository (how often a report says the tests pass, how often the log shows a passing run) inside Django and outside.
7. A reproduction in the official image of django-15315, with the same two folders, GLM-5's change and the same command. It should pass on the installed copy and fail with `PYTHONPATH=/workspace/django`.

How often a fix works, with and without a test of the right copy, is only described. Better models may do both more often, so it doesn't show a cause.

## What we expect

- E1: Measure 1 is at least 60% for all models together.
- E2: Measure 2 is at least 50%.
- E3: Even the best model tests its own change in at most 60% of its sessions.
- E4: Newer models do it more often: Spearman above 0.3.
- E5: At least 50 sessions in measure 3.

## Checks

- 60 runs drawn by lot are read by eye, 30 counted as old copy and 30 as own copy.
- At least 20 sessions of measure 3 are opened one by one, or all of them if there are fewer.
- At least three models are counted again from the original logs, with separate code.
- The reproduction has to work before anything is published.

## Added on December 26, 07:02 UTC, after the count and before this run

Measure 3 found 88 sessions. Reading 20 of them showed a weakness: the benchmark's list of broken tests uses the final version of the test files. In some bugs the fix also changed an older test (in django-11141, 27 of 34 models "broke" the same one). A model that ran its own, older version of that test might have seen `OK` on either copy.

- **Measure 8.** All 88 sessions again, in the official images: the same folders, the model's final patch, the older tests it broke, and the command it ran. Everything runs on the installed copy and on the model's own copy (`PYTHONPATH=/workspace/django`), and the broken tests also run on its own copy before the change. A session counts if the broken tests pass before the change, pass on the installed copy and fail on its own copy.
- E6: about half of the 88 remain. Only the remaining ones will be called "broke it, ran it, was told OK".

## Results, December 26, 08:00 UTC

| | Expected | Found |
|---|---|---|
| Measure 1 | E1: at least 60% | 9,553 of 24,162 runs, 39.5%. 15,005 runs unknown, 1,864 on a `/testbed` the model had written to |
| Measure 2 | E2: at least 50% | 2,564 of 5,962 sessions, 43.0%. 1,429 more have no run with a known copy |
| Best model | E3: at most 60% | 99.5% (Kimi K2 Thinking, GLM-4.7, Qwen3 Coder Next) |
| Measure 5 | E4: above 0.3 | -0.30, 33 models |
| Measure 3 | E5: at least 50 | 88 sessions |
| Measure 4 | | 15,699 times |
| Measure 6 | | inside Django 78.1% of the reports say the tests pass when the bug is fixed and 77.1% when it isn't, elsewhere 79.7% and 75.1% |
| Measure 7 | it works | passes on the installed copy, fails on the workspace and through a link |
| Measure 8 | E6: about half of 88 | 71 of 88 |

E1 to E4 were wrong, E5 was right, E6 was too low.

What we noticed on the way:

- Nemotron 3 Nano has no run with a known copy after a change, so it has no share, and measure 5 uses 33 models.
- The rule for "change to the source" comes from the repository `done`. It takes files whose name starts with `check` for scratch scripts, and with them Django's own `checks.py`. The bugs 11551, 13568 and 16899 are therefore not in measures 1 to 3. We left the rule as it was.
- In a few of the oldest bugs Django is installed as an egg, a third copy. Those runs count as unknown.
- The table by `testbed` and `pip install` in the README was not planned. We looked for a reason after seeing the numbers.
- Three models had been collected before we added the field `python` to `collect.py`. We stopped, added it and collected all 34 again with the same rules.

Checks: the 60 runs were all counted right. Of the 20 sessions of measure 3 drawn by lot, all had the test in the command, the run after the last change and `OK` at the end. Then all 88 were run again (measure 8). Three models were counted again with separate code, the differences are listed in the README. The 60 runs were drawn from those three models, because only their full logs were on our disk and we didn't want to download 14 GB from OpenHands a second time.
- **What helps**, tried on 26 December from 08:12 UTC, after all the counts: three ways to make the environment load the workspace, on one bug from each of the twelve projects (`reproduce/fix.sh`, [run](https://github.com/ChannelMinusOne/strange/actions/runs/51920121270)). Reported to OpenHands the same morning ([#799](https://github.com/OpenHands/benchmarks/issues/799)).
