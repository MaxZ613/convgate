# Report s2-docker: run model-written code in a container

## For the user

- Code written by a model now runs only inside a locked-down Docker container: no network, none of this PC's files or
  settings, nothing it can save, and limits on memory, processor and number of processes.
- A file in an `attempts` folder goes to the container by itself. Asking to run it directly on this PC is refused.
- Starting a container takes about 0.4 s and removing it 0.14 s. A solution with 3,000 truth inputs takes 3 to 4 s,
  against 0.6 s directly.
- All ten `window_top` solutions gave identical results in the container and directly, on all 3,000 truth inputs.
- A fresh reviewer found no escape and no leftover container, but one real fault: a solution could stop a whole run by
  ending in a certain way. That is fixed.
- One choice is open: a solution that crashes its process on every input would take about 38 minutes (question 1).
- Nothing was downloaded, no model was called, nothing is committed.

## Files

- `convgate/container.py` (new): the image, the limits, starting, removing, and telling whose fault a death was.
- `convgate/runner.py`: `command_for` decides where a file runs; replies are bounded and checked.
- `convgate/child.py`: ends itself when the runner is gone. `task.py`: `load_module` refuses attempts.
- `truth.py`, `graders.py`: the place a file runs is chosen by its path. `__main__.py`: odd characters can't stop the save.
- `tests/test_docker.py` (new), `tests/test_runner.py`.

## Results

Tests: 130 passed in 84 s. Of these, 28 are Docker tests: all run, none skipped, 45 s alone. With Docker unreachable they
skip and give the reason. `python -m convgate window_top` prints the same table as before.

| Hostile solution | What happened |
|---|---|
| Connects to 5 addresses, outside and on this PC | none reached |
| Searches the filesystem, environment and mounts for this PC | nothing found, not even Docker's own proxy settings |
| Writes a file in every folder, tries to become root | only `/dev/mqueue` (message queues in memory, gone with the container) |
| Starts up to 200 processes | stopped below 64 |
| Takes up to 1 GB of memory | ended at 512 MB, counted as its failure |
| Loops forever, crashes, closes its pipes | an error for that input; the next input runs |
| Prints 65 MB, returns 100 MB, floods the reply pipe | prints dropped, replies over 1 MB refused |

Ten options and settings (network, read-only, user, capabilities, privileges, ipc, processes, memory, proxies, hash seed)
were each removed once, and the tests noticed each time. That was before the review fixes; a later test reads the rest.

The brief's guess holds: with the `docker` client killed, a looping container was still up. `close()` now removes the
container by name. A stopped or paused container, a missing image and an unreachable Docker all stop the run as our error.

## Time zone (added to the brief during the work)

Every process gets `TZ=EST5EDT`, next to the hash seed, in `FIXED_ENV`. The guess holds from 1970 on: Python on Windows
follows it, including `fromtimestamp` and `.astimezone()`. Sampled every 2.3 days from 1970 to 2128, the two sides agree
except for some weeks a year in 1970 to 1986, where summer time differs. **Before 1970 Windows ignores it** and uses this
PC's own zone. That can't be fixed from here; attempts are not affected, because they only run in the container.

## What else could make a verdict differ between the container and this PC

- Python 3.13.18 there, 3.15.0 here: new functions, changed error texts, Unicode 15.1 against 17.0.
- Outside packages (numpy, pandas, dateutil) can be imported here, not there.
- Linux there, Windows here: file paths, `os.fork`, `signal.alarm`, `strftime` extras such as `%-d`, C maths rounding.
- 512 MB, one processor and 63 other processes there; no limits here. Nothing can be written there, so `tempfile` and
  `multiprocessing` locks fail.
- Speed: a solution near 5 s per input could pass on one side only, or change with how busy the PC is.
- The locale is C there and English (US) here.

So the container's verdict should be the one that counts for everything in the study, hand-written files included.

## Decisions

- Limits: 512 MB, 1 processor, 64 processes. A reply may be 1 MB, a run's replies 20 MB together (`window_top` needs 0.4),
  and a result 50 lists deep. These apply to local runs too.
- Any folder called `attempts` in the path counts, in any letter case, as written or after following links.
- Containers are not removed by Docker itself (`--rm`), because then the reason for a death could no longer be read.
- A memory kill is recognised by Docker's own flag (12 of 12 tries). A kill from outside is recognised by Docker's event log.

## What a hostile solution could still do

- Use a flaw in Docker or in the Linux kernel of Docker's virtual machine. A container is not a perfect wall.
- See the kernel version, processor type and count, the virtual machine's memory size and Docker's internal address.
- Write to the reply pipe. That gains nothing over returning the same values, since it never sees the right answers.
- Use one processor and 512 MB until its time is up, and waste time (question 1).
- If the runner itself is killed: a loop inside C code (such as a bad regular expression) keeps its container running, and
  any other leaves a stopped one. `docker ps -a --filter label=convgate` finds them.
- A copy of an attempt placed outside `attempts/` is treated as trusted.

## Deviations from the brief

None in the contracts. `sleep`-based hostile tests use up to 200 processes and at most 1 GB, as asked.

## Review findings (one fresh read-only reviewer; the fixes were tested, not reviewed again)

| Finding | Outcome |
|---|---|
| H1 `os._exit(137)` looks like a kill from outside and stops the run | Fixed with Docker's event log, test added |
| M2 No limit on deaths: 0.76 s each, about 38 minutes for 3,000 (extrapolated) | Not changed, question 1 |
| M3 No test for the processor, log, core and label options | Fixed: a test reads them from a live container |
| L4 A killed runner can leave a loop inside C code running | Comment corrected; listed above |
| L5 An attempt that isn't UTF-8 crashes the runner | Fixed: it does not load; test added |
| L6 A forged `1e999` arrives as infinity | Fixed, test added |
| L7 Docker's reason is lost when a start fails | Fixed by reading it from the container; no test of its own |

It also interrupted the runner 18 times between 20 and 1040 ms after the start; no container was left.

## Open questions

1. Should a run also stop after, say, 20 dead processes, and show the rest as "not run"? Stage 1 decided that deaths never
   stop a run. A cap would save up to 38 minutes per such solution and can't make a wrong one look right.
2. Should hand-written solutions run in the container too when the study is scored, so all verdicts come from one place?
3. Specs should state the 512 MB limit and that nothing can be written, or a correct solution could be called wrong.

## Blocked

Nothing.
