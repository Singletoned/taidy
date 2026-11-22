---
title: Add an opt-in `taidy security` command
status: backlog
labels:
  - security
  - initiative
created: 2026-11-22
---

## Description

Add an opt-in `taidy security PATH` command that runs security scanners and reports their findings in one shape. It is separate from the default format-and-lint run, so normal `taidy` runs do not change. TruffleHog is removed from `lint` (`TASK-24`) because it sends suspected secrets to vendor APIs. Every scanner here must work without sending file contents off the machine, apart from looking up dependency advisories.

Origin: a Chitty suggestion of 2026-11-11. Chitty wants an occasional security audit of its `main`. Its `TASK-291` (`make audit`) will read `taidy security --json` and write a Markdown report for a planner.

Shared contract, set by the first child and kept by the others:

- `taidy security PATH` takes exactly one file or directory. It finds files with `discover_files_in_directory`, so Git-ignored files and `.venv`, `node_modules` and similar are not scanned.
- `--json` prints `{"findings": [...], "errors": [...]}`. Each finding has `tool`, `rule` (a rule or vulnerability ID), `file`, `line` (an integer, or `null` when not known) and `message`. Each error (a file a scanner could not scan) has `tool`, `file` and `message`. Without `--json` it prints a readable summary.
- Exit 0 when every scanner that applies ran, whether or not it found anything. Exit non-zero, with a plain message on stderr, when PATH does not exist, a scanner that applies is not installed, or a scanner fails to run.
- A scanner applies only when PATH holds files it scans. Each scanner is installed in the Taidy Docker image, so `taidy docker security .` needs no installs on the host.

Children, one scanner each:

1. The command, the finding model and bandit (Python source).
2. pip-audit (locked Python dependencies).
3. `npm audit` (when there is a `package-lock.json`).
4. trivy (`fs --scanners vuln,secret,misconfig`).

Out of scope: checkov, which waits until a repository with containers or infrastructure code needs it. Also out of scope: creating tickets or suggestions from findings, which Chitty does itself.

## Notes

Merged from `TASK-27`, the original Chitty suggestion of 2026-11-11.

## History

- 2026-11-22T09:58:10Z jolly-maroon-jay → backlog
- 2026-11-22T09:58:41Z jolly-maroon-jay: changed description
- 2026-11-22T11:05:55Z jolly-maroon-jay: changed notes
- 2026-11-22T11:22:05Z jolly-maroon-jay: changed description
