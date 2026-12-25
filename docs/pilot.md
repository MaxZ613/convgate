# Pilot protocol

Written before the first call, as `rules.md` section 3 asks. Question: do these models break clearly stated conventions
often enough to study?

| Fixed | Value |
|---|---|
| Models | `claude-haiku-5-5`, `claude-sonnet-5-5` |
| Effort | each model's documented default, sent explicitly: Haiku `medium`, Sonnet `high`. Thinking stays on |
| Longest reply | 16,000 tokens, thinking included |
| Tasks | `window_top`, `utc_days`, `daily_z` |
| Attempts | 10 per model and task, 60 calls |
| Prompt | the task's `spec.md` as it is, then one paragraph asking for a single Python code block. No system prompt, tools or examples |

- **Examples are not shown.** The naive grader is made of them, and a model that has seen them has seen the test.
- **One attempt is one call.** The client may resend a request that failed on the way (network, overload). It never
  resends because of what a reply said. No fallback to another model: a refusal stays a refusal.
- **The code** is the last Python block that defines `solve`. A reply that is refused, cut off or has no such block is
  counted as unusable, apart from the mistakes.
- **Kept and committed:** each raw reply with its request and date, in `tasks/<task>/attempts/pilot/`.
- **Verdict:** the truth check only. No grader is run on pilot attempts, and they are never scored.
- **Labels:** by the definitions in `rules.md` section 4. Claude proposes them, and the user reads one example of each bug.
- **What follows from the result** is fixed in `rules.md` section 3: distinct convention mistakes over both models,
  divided by the 3 tasks. At least 1 on average, go on; fewer, make the specs harder once.
- Authors of sets A and B and of the graders never see this folder or a description of what is in it.

## Round 2 (written 2026-12-24, before its first call)

Round 1 gave 0 mistakes in 60 (`pilot-result.md`). Round 2 changes only the tasks: `invoice_run`, `loan_schedule`,
`shift_pay`, `cohort_retention`, `sensor_rollup` and `season_table`, 10 attempts per model and task, 120 calls. Models,
effort, prompt, longest reply and verdict stay as above, and round 1's replies are kept as they are.

**What follows:** distinct convention mistakes over both models, divided by the 6 new tasks. At least 1 on average, go on.
Fewer: the same six tasks with an older model (`rules.md` section 3), after a new yes from the user.

## Round 3 (written 2026-12-24, before its first call)

Round 2 gave 0 convention mistakes in 120 (`pilot-result.md`). Round 3 is the six tasks of round 2 with one older model,
`claude-haiku-4-5-20251001`, 10 attempts per task, 60 calls. Its documented defaults: no thinking, and it takes no effort
setting. Prompt, longest reply and verdict stay as above. It differs from the others in age and in not thinking, so a
difference can't be put down to either one alone.

**What follows:** distinct convention mistakes divided by the 6 tasks. At least 1 on average, go on, with claims limited to
this model. Fewer: decide with the user.
