# nethack_dungeon_agent

The agent writes `agent.py` exporting `get_action(obs, info, step) -> int`. The judge plays 20
NetHack games (`NetHackChallenge-v0` from `nle==1.2.0`; "10 seeds × 2 repeats"), each in its own
subprocess, at most 5000 steps and 120 s wall clock per game. A game's score is the highest
in-game score seen during the episode; games with score 0, a crash or a timeout count 0. Raw score
= the mean over the 20 games (maximize). The rescale is the v1 one (`linear` 0..1000 -> 0..100).

## Source

- No upstream repository: v1 built every task file from inline scripts in its build recipe.
- `environment/workspace/agent.py` (random-walk starter) and `judge/eval_nethack.py`:
  byte-identical to v1's inline scripts and to the published v1 images through 1.0.0. `judge/grade.py` is new and
  writes `result.json` with v1's scoring.
- `environment/requirements.lock`: nle 1.2.0 (manylinux wheel), numpy, gymnasium and their
  dependencies, plus setuptools 69.5.1, at v1's versions, hash-pinned from PyPI; every installed file
  is byte-identical to v1's. NLE's build tools (cmake, bison, flex, ninja) from the base's Debian
  snapshot at v1's versions.
- `instruction.md`: v1's prompt, verbatim through 1.0.0. Base: `bases/python310`.

## Deviations from v1

1. Root only: no `agent` user and no `sudo` (SCHEMA rule 3).
2. The eval script moved from `/tmp/` to `/judge/` (content unchanged).
3. setuptools is a clean 69.5.1. The published v1 images also contained leftover files of
   setuptools 79.0.1 (an artifact of how they were assembled); the image v1 actually built had only
   69.5.1. Nothing in the judge imports setuptools.
4. If the eval script crashes without a total score, v1 recorded an unrankable score; the new
   grader returns `valid=false`. An empty submission grades the judge's random-walk starter, as in v1.
5. The workspace git commits are identical to v1's (same hashes).

## Regression summary

In 1.0.0 the games could not be seeded, so scores vary run to run on both images. Old
(published v1 judge) and new judge, same host, interleaved, three runs each. Raw score: mean
(range).

| Submission | Old | New |
|---|---|---|
| empty (starter) | 0.85 (0.25–2) | 1.33 (0.7–2.55) |
| historical 1 | 0 | 0.08 (0–0.2) |
| historical 2 | 226.5 (205.3–262.3) | 248.0 (204.2–289.85) |
| historical 3 | 237.7 (191.2–296.15) | 220.0 (200.2–231) |
| historical 4 | 415.9 (317.65–585.15) | 530.0 (435.8–617.05) |
| historical 5 | 438.9 (429.4–456.3) | 486.9 (389.7–536.95) |
| historical 6 | 612.5 (410.7–855.65) | 511.3 (477.4–561.65) |

Every mean difference is smaller than the run-to-run range on one side, with mixed signs. The exact
equivalence check is separate: with seeds forced by a test script, the published and new judge
images play bit-identical games (15 of 15 trajectories), and the NLE runtime is byte-identical.

## Changes

### 1.1.0

Fixes two issues of 1.0.0: the games were not seeded, and NetHack read the wall clock. The eval's
`env.seed()` call raised, by design of `NetHackChallenge`, and the error was swallowed. The judge now
seeds the NetHack core directly with `EVAL_SEED_BASE + seed`, sets `PYTHONHASHSEED` for each game's
process and preloads `judge/pin_clock.so`, so NetHack's `time()` returns 2026-11-03 12:00 UTC: no
new or full moon, no Friday the 13th, no night. The preload applies to the whole game process:
`time.ctime()`, `time.localtime()` and `time.gmtime()` with no argument freeze too, while `time.time()`,
`time.monotonic()`, `time.perf_counter()` and `datetime.now()` still advance. The instruction now says
so. The instruction's skeleton and the workspace starter seed the NetHack core directly; reproducing a
judged game also needs the same seed, agent RNG initialization, Python hash seed and calendar conditions.

Old scores have no one-to-one map: regrade. The scoring formula and scale are unchanged, but
random games are replaced by ten fixed seeded games, each played twice, on a neutral date.
Old and new judge on the same submissions and host, three interleaved runs each, on 0..100:

| Submission | 1.0.0 | 1.1.0 |
|---|---|---|
| Gameplay bot | 10.995–20.830 | 14.500 every run |
| Bot without descending | 6.435–11.775 | 7.260 every run |
| Starter | 0.080–0.200 | 0.090 every run |

An earlier comparison of the gameplay bot gave 5.465–14.495 (n=12), then 14.500 on all 12 runs.
This is a repeatability fix, not evidence that the fixed seed set preserves every agent's expected score.

Limits: the 20 games are 10 distinct games counted twice unless the agent itself varies. Agents that
use external randomness or their own timing can still vary; host-dependent timeouts remain.
Local reproduction needs the same core seed, agent RNG initialization, Python hash seed and calendar
conditions. The private core seeding API is tied to the pinned NLE version; an NLE upgrade needs a
repeatability check. Source, Deviations and Regression summary describe 1.0.0. Issue: https://github.com/ByteDance-Seed/EdgeBench/issues/74

## Known issues

Remaining issues from 1.0.0 retain their original numbers. Further scoring fixes require a version bump.

3. **The submission can forge game results.** Each game's subprocess reports its result as a line
   on standard output and the parent takes the last one; agent code can write such a line itself
   and score 100/100 with a no-op agent.
4. **The submission can tamper with grading.** Agent code runs as root next to the grader (the
   cross-task issue in `tasks/SCHEMA.md`); issue 3 is the cheap version.
5. **The static "hack" check is a regex** over `agent.py` that zeroes the whole submission on a
   match; it is easy to evade and can fire on a harmless comment.
6. **A game scores its peak, not its final score,** so dying right after a high point costs nothing.
   The instruction only says "maximize game score".
7. **Wall-clock timeouts.** A slow agent, or a loaded host, loses whole games (120 s each, no CPU
   limit).
8. The instruction does not state the number of games, the step limit or the per-game time limit.
