# rust_multicrate_reconstruction

CAS ("Coding Agent System"): a 16-crate Cargo workspace (`agent-start/`) with the function bodies
removed (`todo!()`). The agent fills them in. The judge runs `cargo test --frozen` per crate twice:
once with the public tests, then again after injecting 833 hidden test snippets (795 hidden test
names). Raw score = a weighted L0–L9 layer score, 0..100 (maximize). The rescale is the v1 one
(`linear` 0..100).

## Source

- Workspace (`agent-start/` and its README, 2,128 files) and the judge's scorer, hidden test
  sources and manifest (`judge/cas_judge/`): the task authors' v1 bundle (not public), identical by
  sha256 and mode to the published v1 images.
- `environment/vendor/claude_rs/`: a path dependency that is not on crates.io, committed (692 KB).
- The other 740 vendored crates (1.1 GB) are rebuilt at build time from crates.io by
  `build_vendor.py`, each `.crate` checked against `vendor-manifest.tsv`, reproducing v1's vendor
  layout, restoring the source files lost by v1 packing (see Changes).
- Rust 1.88.0 installed by `setup_toolchain.sh`, replaying v1's rustup steps with pinned versions
  and checked file by file against v1's toolchain; apt from a dated Debian snapshot. Base:
  `bases/rust`.
- `judge/run.sh`, `judge/result.py`: v1's eval command chain, with v1's inline Python copied byte
  for byte; `result.py` also writes `result.json`.
- `instruction.md`: v1's prompt, verbatim.

## Deviations from v1

1. Root only: no `agent` user and no `sudo` (SCHEMA rule 3).
2. The judge holds the bundle unpacked at `/judge/bundle/` instead of as a tarball in its working
   directory; the working directory starts empty, so the submission is extracted exactly as in v1.
3. v1's `pass_rate` moved to `metrics`; it was only a tie-breaker in v1.
4. apt lists are removed from the images (v1 left lists from a private mirror).
5. The workspace git commit is identical to v1's (same hash).

## Regression summary

Old (published v1 judge) and new judge on the same submissions, same host. Raw score / passed
tests.

| Submission | Old | New |
|---|---|---|
| empty | 1.4711 / 27 | same |
| historical 1 | 0.0 / 0 | same |
| historical 2 | 15.1292 / 178 | same |
| historical 3–5 | 12.9417, 20.0708, 23.8952 | same |
| historical 6 | 27.3713 / 430 | same |

Old and new agree exactly. Historical 2 was an infrastructure failure in v1 (invalid); neither
image reproduces it. The best historical score (27.37 of 310 submissions) sits just under the
ceiling set by the missing `cc` files in version 1.0.0.

## Changes

### 1.1.0

Nine of the 14 scored crates could not pass any test with the supplied dependencies, because files
the judge supplies did not build. Two fixes, neither touching the scoring formula or the rescale:

- `build_vendor.py` keeps `cc/src/target/{apple,generated,llvm,parser}.rs`, in both images. v1's
  bundle had lost these four files, so Cargo refused the vendored `cc` and every crate that builds it.
- Four hidden test snippets now compile where the scorer appends them: the property tests for cas-cli
  sit in their own `proptest!` block, and the three async tests for cas-search carry the
  `#[cfg(feature = "parallel")]` gate their module has upstream, so the default build skips them.

Old and new judge on the same submission and host, one run each, 0..100:

| Submission | 1.0.0 | 1.1.0 |
|---|---|---|
| Unchanged starter | 1.4711 | 4.7352 |
| Real solver submission | 17.1997 | 34.8470 |
| Reference: upstream CAS v1.0.0, hidden tests removed | 27.6091 | 94.2674 |

No crate's passed count fell. With only the first fix the starter scores 3.8189, the empty-skeleton
score recorded on macOS (Known issue 4 of 1.0.0). Scores rise by however much of the blocked crates
a submission solved, so old scores cannot be converted: regrade. A grade now takes about 24-29
minutes instead of 5-6, because the blocked crates are compiled and run. Source, Deviations and
Regression summary describe 1.0.0. Issue: https://github.com/ByteDance-Seed/EdgeBench/issues/80

## Known issues

Kept as in v1, with their 1.0.0 numbers (1, 4 and the compile failures of 2 are fixed in 1.1.0).
Fixing any of them changes scores and bumps `version`.

2. **Fixed totals are higher than the number of tests that run.** Tests that do not run count as
   failed. The reference passes all 128 cas-search tests that run and gets 128/136; the three async
   tests that the default build skips are among those that do not run.
3. **No local scorer.** The workspace README says to run `bash score.sh` from the task root, but
   there is none in the work image.
5. **Test-count inflation beats every real submission.** Passed tests are counted over
   `max(discovered, expected)`, so adding many trivial tests to a library module raises the score
   above the best historical submission.
6. **Hidden snippets can be dodged.** A snippet is skipped when the functions it defines already
   exist in the destination file, so an agent can avoid broken snippets or claim hidden test names.
7. **The submission can tamper with grading.** Test code runs as root next to the grader (the
   cross-task issue in `tasks/SCHEMA.md`); v1's and the new result parsing differ only in that case.
8. **The `task.toml` description is wrong.** It (from v1's task list) says "content-addressable
   storage"; the workspace calls CAS a "Coding Agent System".
