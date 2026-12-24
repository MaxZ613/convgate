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
