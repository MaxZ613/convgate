# Brief s2-docker: run model-written code in a container

Model: Opus (untrusted code). Budget: 60 minutes wall clock. Read `CLAUDE.md`, `docs/rules.md`, `convgate/`,
`tests/test_runner.py`, `docs/briefs/s1-one-report.md`.

**Goal:** solutions written by a model are run by the same runner and get the same kind of results, but only ever inside
a Docker container. `runner.run(..., command=...)` is the piece to build on; extend it, don't write a second runner.

**Seen:** Docker 29.10.1 works here. The image is already downloaded and starts:
`python:3.13-slim@sha256:493c6c74ffc9a9c235ac232846b1fef2820e08dcdf3ac3218b31a9ca074ff66d`. Never pull; use `--pull never`.
**Guess:** killing the `docker` client leaves its container running, so a solution in an endless loop would live on.
Confirm it, and make `close()` really end the container.

**Contracts**
- The container has no network, no mounts at all (pass `child.py`'s source on the command line or through stdin), a
  read-only root, an unprivileged user, all capabilities dropped, no new privileges, and limits on memory, CPU and number
  of processes. It gets nothing from this PC's environment. The hash seed is fixed as in local runs.
- No container of ours is left after a normal run, a timeout, a crash, or an exception in the runner. Name or label them
  so they can be found; never touch a container we didn't start.
- Timeouts mean the solution's time, not the container's start-up. A Docker failure (not running, image missing) is our
  error and stops the run; it never counts as a wrong solution. Running out of memory is the solution's failure.
- Reading a reply is bounded: a solution that returns or prints something huge can't exhaust this PC's memory.
- Model attempts live in `tasks/<task>/attempts/`. One place decides how a file is run, and a file there can never be run
  locally: the local command refuses it. `python -m convgate <task>` keeps listing only `correct/` and `wrong/`.
- A solution could try to forge replies by writing to the reply pipe. Say in the docstring what is and isn't prevented.

**Owned files:** `convgate/` (all), `tests/test_runner.py`, `tests/test_docker.py`. Not: `tasks/`, docs, `CLAUDE.md`
(give the lines it needs in the report).

**Tests:** hand-written hostile solutions, harmless if the box fails: tries the network, lists the filesystem for this
PC's files, reads the environment, writes to disk, starts many processes (at most 200, each sleeping briefly), uses too
much memory (cap it at 1 GB in the test), loops forever, prints a lot, returns something huge. Each shows the limit
holding and no container left. Also: all `window_top` solutions get identical results in the container and locally. The
Docker tests skip with a clear reason when Docker isn't running. Keep them under about a minute in all.

**Done when:** all tests pass, with Docker tests run and not skipped; `python -m convgate window_top` prints the same table
as before; a fresh read-only reviewer has tried to find an escape, a leftover container or a wrong verdict, each finding
fixed or rejected with a reason; `docs/briefs/s2-docker-report.md` exists in the shape of the stage 1 report, with
start-up time per solution.

No downloads, no model calls, no new dependencies. Don't commit, push or switch branches. Stay inside your worktree.
Stop only containers you started.
