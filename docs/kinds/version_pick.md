# Kinds of mistake: `version_pick`

From `tasks/version_pick/spec.md` alone. The order means nothing.

| Kind | Rule it breaks | The mistake |
|---|---|---|
| parts as text | Parts are compared as whole numbers | `10` is put before `9`. |
| parts not written | Parts that are not written count as 0 | `1.2` and `1.2.0` are treated as different versions. |
| place of `fix` | `fix` is above the version without a stage | A `fix` version is put below the plain one, like the unfinished stages. |
| missing counter | A stage without a counter has the counter 1 | It is given 0 or treated as a separate, lower version. |
| unfinished under `below` | `below` a version without a stage shuts out its unfinished versions | They are let through because they are lower. |
| `below` with a stage | That extra rule holds only if `V` has no stage | Unfinished versions are shut out for a `V` with a stage as well. |
| reach of `upto` | Only the parts written in `V` are looked at | The whole version is compared, so later parts or a stage put it above `V`. |
| what opens unfinished versions | Only an unfinished `from` limit with the same number | They are always let in, never let in, or let in for other numbers too. |
| withdrawn and installed | A withdrawn release stays on offer if it equals `current` | It is ruled out all the same, or only the same spelling is let through. |
| length of the wait | More than `wait` days | A release that is exactly `wait` days old is offered. |
| who has to wait | `fix` releases don't wait | They are held back like the others. |
| choice of the line | The lowest line taking part, if something is installed | The highest version of all lines is picked. |
| no step back | Only versions not lower than `current` take part | A version lower than `current` is picked or decides the line. |
| builds of equal versions | Listed lowest `build` first, picked highest `build` | The list and the pick use the same direction, so one of them is wrong. |
