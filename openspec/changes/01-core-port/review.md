<!-- reviewed: sha256:9da9101fd812f0f2 -->
# Review: 01-core-port, round 4
Reviewed: proposal.md (114), design.md (579), tasks.md (576), review.md of round 3 (39), specs/testing/unit-tests/spec.md (45). I counted the scenario headings of all ten spec files (211); `git status` shows the specs unchanged since round 3. The revision diff /private/tmp/claude-501/s/949664490911/scratchpad/plan/diff-01-core-port.patch (219). From 00-repo-foundation: design.md (472), tasks.md (326), specs/delivery/repo-conventions/spec.md (252) and the verdict of its review.md (APPROVE, round 3). Also checked against: pyproject.toml (158), the triggers of .github/workflows/ci.yml, uv.lock (keyring 25.7.0), the file list of tests/unit/, and the mypy settings in leikom-sdk's Makefile and pyproject.toml. In leikom-sdk scripts/key_tool.py: l.560-579 (`run`, `subprocess.run(args, …)`), l.602 (`urllib.request.Request`), l.2396-2495 (`witness`, `check_file`), l.2665-2689 (`file_state`) and l.2970-2994 (`main`), plus a search for nested `if`s and PEM headers in the tool and its tests.
Prior round: APPROVE with 3 Nits (no test can fail on `list` opening a value file; "all written" is more than `whole()` writes; task 9.1 does not say how the two-configs test proves its reads).

## Findings
### N1 [Nit] CI does not run on a stacked pull request, so the coverage sentence holds only after retargeting
Where: tasks.md:10-12 and :16; .github/workflows/ci.yml:11-13
Problem: The new preamble says CI's `Unit Tests` holds `keyrotator/` to the 90 % floor "on each pull request". ci.yml runs only for pull requests whose base is `main` (`pull_request: branches: [main]`). Pull requests B, C and D are based on the previous branch, so they get no CI run until GitHub retargets them to `main` after the one before merges. Until then the local `--cov` run is the only floor check. The existing "once … CI is green" also means B to D cannot be marked ready before their predecessor merges. The local check already prevents a defect; this is about accuracy and setting expectations.
Required change: Say it in the preamble: while a pull request is based on another one's branch, CI does not run on it. The local `uv run pytest tests/unit -q --cov=keyrotator` is the check during that time, and the pull request is marked ready once it targets `main` and CI is green.

### N2 [Nit] 00's `B` family refuses the obvious port of the cached `repository()`
Where: design.md:115-116 (Decision 3, "answers `repository()` once (the key tool's cached `repository()`)"); tasks.md 8.1 (l.171-172)
Problem: 00 measured the key tool as it is written. Its two caches are module-level `functools.cache` functions, so no `B` finding showed. The port moves `repository()` onto `GitHubCli`. A direct `@functools.cache` on a method is `B019` (cached-instance-method), which fails `make lint`. The alternatives differ in shape: `cached_property` turns the call into an attribute, and a field needs care on a frozen dataclass. That is a small choice left to the implementer. `KeychainConnection` already names its mechanism (a field outside `repr` and comparison).
Required change: Name how `GitHubCli` remembers its answer. Either the same mechanism as `KeychainConnection`, or `functools.cached_property` together with the resulting call shape.

### N3 [Nit] Decision 6 claims more for ruff than it checks
Where: design.md:201-204
Problem: The decision says a process or a URL opener anywhere else in the package "fails `make lint`". 00's Decision 4 itself states that `S603` fires only for an argument list that is not all literals. `S607` misses an absolute literal path, and `S310` misses a literal `https` URL. So `subprocess.run(["/usr/bin/security", …])` in another module passes. Only printing has a test behind it (`test_the_package_prints_through_one_function`).
Required change: Reword it to say ruff reports a process or an opener elsewhere whose arguments or URL are not literals. Alternatively, extend the package search test to `subprocess` and `urllib.request` outside `safety.py`.

## Previous findings
- N1 (round 3): still open. specs/core/steps/spec.md:275 still promises that `list` opens no value file, and no scenario or test can fail on that.
- N2 (round 3): still open. specs/core/safety/spec.md:126 and specs/core/steps/spec.md:270 still say "are all written".
- N3 (round 3): still open. Task 9.1 still does not say that `opened(root_b)` stays empty while `validate` runs on the first Config.

## Summary
The revision carries out every edit that 00's "Effects on later changes" and its Workflow follow-up ask of 01, and I checked each against its source:
- **mypy hook:** task 6.1 no longer edits it, and the proposal and design no longer plan `additional_dependencies` or `--ignore-missing-imports`.
- **safety.py:** task 3.1 adds the per-file ignore (`T201`, `S603`, `S310`) after a comment line, which satisfies `test_every_per_file_ignore_carries_its_reason`. Nothing in 00 pins the exact set of per-file ignores, and adding `--strict-markers` to `addopts` does not conflict with 00's "no `--cov`" test.
- **noqa lines:** the two `# noqa: BLE001` are the key tool's l.2487 (`check_file`) and l.2985 (`main`).
- **DTZ006:** the `fromtimestamp` call at l.2680 formats with `%Y-%m-%d %H:%M`, so `tz=UTC` followed by `.astimezone()` prints the same text.
- **SIM102:** the only nested `if` with nothing else in its block is `witness` at l.2409-2410.
- **Tests:** the five ruff findings in the key tool's tests match 00's measurement, and task 1.1 marks 00's two new test modules.

Nothing round 3 approved is broken. The specs are untouched, and the Scenario coverage table still has 211 rows for 211 scenarios (model 11, value-files 31, ledger 6, safety 24, connections 8, steps 49, github-store 13, openrouter 40, basic-providers 24, unit-tests 5), with the same task numbers. The biggest remaining risk is whether pull request A alone reaches the 90 % floor: some `model.py` methods are first exercised by pull request B's step tests. The plan's rule (add tests before marking ready) covers it.

VERDICT: APPROVE
