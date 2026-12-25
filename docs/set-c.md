# Set C protocol

Written before the first call, as `rules.md` section 3 asks. Set C holds the mistakes a model really makes.

| Fixed | Value |
|---|---|
| Model | `claude-haiku-4-5-20251001`, with its documented defaults: no thinking, and it takes no effort setting |
| Longest reply | 16,000 tokens |
| Tasks | all 24, the pilot's 9 included |
| Attempts | 10 per task, 240 calls |
| Prompt | the task's `spec.md` as it is, then one paragraph asking for a single Python code block. No system prompt, tools or examples |

- **One attempt is one call.** The client may resend a request that failed on the way (network, overload). It never
  resends because of what a reply said. No topping up.
- **The code** is the last Python block that defines `solve`. A reply that is refused, cut off or has no such block counts as
  unusable, apart from the mistakes.
- **Kept and committed:** each raw reply with its request and date, in `tasks/<task>/attempts/c/`.
- **Not before the graders are frozen.** The script checks `docs/hardening/frozen.json` first.
- **Order after the calls:** truth check, labels with the graders' verdicts hidden (`rules.md` section 4), the user's check of a
  sample and of unclear cases, then scoring.
- Pilot attempts are not part of it. The 9 pilot tasks are also reported apart: the study went on because this model fails
  at them.
