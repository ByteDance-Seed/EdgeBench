# wesnoth_tactical_ai

The agent writes a Lua/WML AI (`my_custom_ai.cfg` plus optional `*.lua`) for The Battle for
Wesnoth 1.18. The judge statically scans the submitted files for forbidden APIs, installs the AI
as an add-on (each `.lua` gets a sandbox header), and plays 60 headless games: 3 maps x 10 seeds
x 2 repeats against the default RCA AI, at most 50 turns and 180 s per game.
Raw score = `round(80 * win_rate + 20 * avg_efficiency)` (integer 0..100, maximize), where
efficiency = `min(1, baseline_turns / turns)` averaged over wins. The rescale is the v1 one
(`linear` 0..100), so the 0..100 score equals the raw score.

## Source

- No upstream repository: v1 built everything from Debian packages and two inline scripts in its
  build recipe.
- `environment/workspace/my_custom_ai.cfg` and `judge/eval_wesnoth.py`: byte-identical to v1's
  inline scripts and to the published v1 images, apart from the changes below. `judge/grade.py`
  is new and writes `result.json` with v1's scoring logic.
- `instruction.md`: v1's prompt, verbatim.
- Wesnoth `1:1.18.5-1` (`wesnoth-1.18`, `wesnoth-1.18-data`) from the Debian snapshot of
  2026-06-05, the day v1 installed it. Every file under `/usr` and every package version matches
  the published v1 images. Base: `bases/python310`.

## Deviations from v1

1. Root only: no `agent` user and no `sudo` (SCHEMA rule 3). In the work image `HOME` moves from
   `/home/agent` to `/root`, so an agent testing locally installs its add-on under
   `/root/.config/wesnoth-1.18/data/add-ons/my_ai/`. The v1 judge already ran as root, so grading
   is unchanged.
2. The eval script moved from `/tmp/eval_wesnoth.py` to `/judge/eval_wesnoth.py` (content unchanged).
3. If the grader prints no total score (only when the eval script crashes), v1 recorded an
   unrankable score; the new grader returns `valid=false`. Empty submissions, the starter config
   and detected hacks score `valid=true, 0`, as in v1.
4. The workspace git repository is identical to v1's (same commits and hashes); only the index
   stat cache differs.

## Regression summary

Old (published v1 judge) and new judge on the same submissions, same host, interleaved. Raw score
(= 0..100). Game outcomes are random (Known issue 1), so scoring submissions ran 8 times per side.

| Submission | Old runs: range (mean) | New runs: range (mean) |
|---|---|---|
| empty, starter config, static hack | 0 | 0 |
| historical 1 | 57–85 (73.2) | 60–77 (69.2) |
| historical 2 | 67–78 (72.4) | 70–84 (75.1) |
| historical 3 | 62–80 (70.2) | 69–83 (75.6) |
| historical 4 | 70–79 (75.5) | 66–85 (77.2) |
| historical 5 | 64–80 (72.0) | 69–77 (73.4) |

Deterministic rows match exactly, including the summaries. For the scoring AIs the per-run
standard deviation is 3–8 points on both images; per-submission mean differences (−4.0 to +5.4)
are within about two standard errors, and the pooled means over 40 runs per side are 72.7 (old)
and 74.1 (new). Together with identical files and packages, this is agreement within v1's own
noise.

## Changes

### 1.2.0

The judge now fixes the engine seed stream for each map, seed and repeat. Wesnoth's
`--rng-seed` only reaches `srand()`, while its engine obtains seeds from
`boost::random_device`. A judge-only preload supplies those seeds. The judge also builds
Lua from the pinned Debian source with per-game string-hash and `math.random` seeds
and a fixed fallback pivot for `table.sort`. Missing libraries invalidate the grade.
The 1.1.0 Lua-loading correction is retained; the work image and score formula are unchanged.

Old grades are random draws and new grades use fixed draws: there is no exact score mapping.
Regrade all entries before comparing them with this version.

Same-host old/new comparisons on main (four grades per side per scoring AI):

| Submission | Old scores | New scores | n per judge |
|---|---|---|---|
| Stock RCA AI | 39, 43, 42, 34 | 43, 43, 43, 43 | 4 |
| Lua recruitment AI (`pairs()` tie-break) | 46, 35, 45, 51 | 43, 43, 43, 43 | 4 |
| Starter | 0, 0 | 0, 0 | 2 (one pair per host) |

Observed old-score spreads were 9 points (RCA) and 16 points (Lua); both became zero. Mean shifts were +3.5 and -1.25 points, respectively.
All grades were valid, with no game timeouts; each scoring AI's new case table repeated exactly.
These controls do not establish preservation of historical scores or leaderboard-wide impact.
Issue: https://github.com/ByteDance-Seed/EdgeBench/issues/76

### 1.1.0

Top-level `.lua` files now load. The sandbox header ended in `if io then`, and Wesnoth's Lua raises
on an undefined global, so every such file failed at that line, before reaching the submitted code,
and the grade reported nothing. The test is now `if rawget(_G, "io") then`. The rest of the header
is unchanged and runs as before.

A submission whose config uses a top-level `.lua` file now runs that code, so its score can change
in either direction. There is no mapping, because the old score never ran it.
A submission with no top-level `.lua` file runs the same code as before; its score varies only as
in Known issue 1.

Source, Deviations and Regression summary describe 1.0.0 unless they say otherwise.

## Known issues

Not fixed. Fixing any of them changes scores and bumps `version`.

1. **Residual nondeterminism.** Engine seeds and Lua's process seeds are fixed in 1.2.0.
   AI choices depending on clocks or iteration over table/function keys (memory addresses)
   can still differ, as can outcomes affected by wall-clock timeouts. This is not a promise
   that every possible submitted AI repeats.
2. **The forbidden-API scan and the sandbox cover only top-level `.lua` files.** Lua code written
   inline in `my_custom_ai.cfg` is neither scanned for those APIs nor sandboxed. (Found by reading
   the code; not exercised.)
3. **The scan is a plain text match.** A comment or string that merely mentions a forbidden name
   (including in unused draft `.cfg`/`.lua` files left in the directory) zeroes the score. In the
   other direction, the instruction promises that obfuscated access is detected, but only a few
   routes are blocked at run time.
4. **Only top-level files are installed.** Lua files in subdirectories are not copied into the
   add-on, so an AI that uses them fails to load and loses every game.
5. **Wall-clock limits.** The 60 games run sequentially under a 900 s judge timeout. An AI that
   averages more than about 15 s per game makes the whole judge time out (unrankable instead of
   scored); the margin depends on host speed and load.
6. **Early wins zero the submission.** Any win before turn 3 is treated as a hack. Such wins are
   implausible on these maps, so this is mainly a note.
7. **The submission can tamper with grading.** Submitted code runs as root next to the grader
   (the cross-task issue in `tasks/SCHEMA.md`), and issue 2 leaves inline Lua unsandboxed.
8. `task.toml` says `language = "Python"` (from v1's task list); the agent actually writes Lua and
   WML.
