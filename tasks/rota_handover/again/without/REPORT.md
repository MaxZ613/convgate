# rota_handover: report

Rounds used: 1 of 3. The rereading after it found nothing to change. Both right solutions pass on all 40 seeds at every size, with both
graders, and on the plain random inputs. The folder has no wrong solutions, so nothing here measures how many the graders catch.

`scratch/stress.py` also ran the properties on 3,000 of my inputs and 4,000 odd allowed ones (years 2000 and 2099, 200 days off,
60 turns, 20 covers): no right answer rejected, no changed input that isn't allowed. After that I only filtered days off before
2000 out of the generator.

## Properties

`check`
- (1) keys, types, time format, names from `people`; everyone once in `points`; order of `points`, ties by `people`
- (1) stretches lie in the report, are not empty, follow each other without a gap; neighbours differ
- (2) the lengths of the stretches add up to the report
- (1) bounds on points: at least one an hour, at most two, each stretch rounded up; none without a stretch
- (1) outside covers a turn has one holder, who has no day off touching it
- (1) no two planned turns in a row for one person, for turns no swap names

`changes` and `compare`, all (3); each input gets 3 of the 5 where they fit
- `cover`: one more cover anywhere in the list; it holds except under later covers, all else stays
- `swap`: one more last swap; it exchanges the two holders, or is void if one is not free; all else stays
- `shorter`: the report loses time at its start or end, within one date; stretches are cut, points fall by 1 or 2 an hour
- `moved`: all times moved, new names; stretches move along, points stay, double or halve where the kind of day says so
- `reworded`: no effect. Turns added before (leaving the queue as it was, with people passed over, or vacant) and after; a
  person who is never free; days off on turns already blocked or outside the rota; a cover cut in two, hidden or outside the
  report; swap pairs reversed or done twice; order of `days_off`
- `cover` and `swap`: whoever keeps all stretches keeps the points

## For the reviewer

- The two bounds on points meet for stretches of 30 minutes or less, where both give 1.
- "None without a stretch" fixes the points of such a person at 0.
- `swap` works out from `days_off` whether the added swap is void. The holders come from the output, not from planning.

## What no allowed property catches directly

- Who gets a particular turn, and whether a vacant turn had to be vacant: saying so would follow the planning rule. Only the
  changes test it, so a planning mistake that is the same before and after every change gets through.
- The exact points of a stretch that mixes weekdays and weekend. They are tested only through cuts and moves.
- A change that cannot see the output: `swap` often adds a void swap (about 6 in 10), and if one of its turns is covered or outside
  the report, only the other turns are compared.

## Deviations

None from the brief. No wrong solutions written or run. `check.py` was read, and `scratch/stress.py` runs it on right answers; the two files
neither import nor copy it.

Outside this folder: opened, listed or searched nothing. The project's and user's CLAUDE.md came with my instructions, and
nothing in the two files comes from them.
