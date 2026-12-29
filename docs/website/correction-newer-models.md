# Correction to the live post: newer models

*Proposed 2026-12-28. Nothing here is on the website yet. The page: https://maxzhou.net/notes/newer-models-fewer-mistakes. The full corrected text is [post-newer-models.md](post-newer-models.md).*

12 changes, in the order of the page. Everything else stays. The first post needs none.

## 1. Under the introduction, a new line

Add:

> *Corrected on 28 December 2026: two answers we had counted as right are wrong, so many numbers changed a little. No conclusion changed.
> [What we corrected](#what-we-corrected) has the details.*

## 2. In short, point 2

Now:

> It was 17% and 13%, against 1% to 2%

New:

> It was 17% and 14%, against 1% to 2%

## 3. One mistake, not several: table

Now:

> | Wrong answers, of 240 | 193 | 49 | 65 |
> | Mistakes in them | 665 | 53 | 74 |

New:

> | Wrong answers, of 240 | 193 | 50 | 66 |
> | Mistakes in them | 668 | 55 | 76 |

## 4. Chart, first pair of bars

Now:

> Haiku 5.5 (14 tasks),3.46,1.05

New:

> Haiku 5.5 (14 tasks),3.49,1.06

## 5. Chart, second pair of bars

Now:

> Sonnet 5 (15 tasks),3.51,1.12

New:

> Sonnet 5 (15 tasks),3.53,1.12

## 6. Chart caption

Now:

> "The differences are -2.41 (95% interval -3.21 to -1.65) and -2.40 (-3.28 to -1.54)."

New:

> "The differences are -2.43 (95% interval -3.22 to -1.66) and -2.41 (-3.30 to -1.54)."

## 7. What gets past the tests: table

Now:

> | Haiku 5.5 | 0.8% | 17.2% | +16.5 (1.6 to 34.9) |
> | Sonnet 5 | 1.8% | 13.3% | +11.5 (1.5 to 25.3) |

New:

> | Haiku 5.5 | 0.8% | 17.3% | +16.6 (1.6 to 35.1) |
> | Sonnet 5 | 1.8% | 13.7% | +12.0 (1.5 to 26.0) |

## 8. Below that table

Now:

> Two tasks supply 72% to 80% of them.

New:

> Two tasks supply 73% to 80% of them.

## 9. The paragraph after that

Now:

> 3.9% and 5.9% were wrong and still passed

New:

> 4.3% and 6.3% were wrong and still passed

## 10. A gap in our own tests, a new paragraph at the end

Add:

> One more wrong answer from each newer model nearly always gets past our tests in this task. We had counted both as right at first; see [What we corrected](#what-we-corrected).

## 11. What this doesn't show, first point on trust

Add:

> Claude added seven more in the correction, knowing which model wrote what.

## 12. A new section, just before Earlier work

Add:

> ## What we corrected
>
> To decide which answers are right, we compare them with known right answers on inputs that the tests never see. For the room-booking task, those inputs had a gap. The task is to list the bookings in a
> period, and a booking can be moved into it from a later date. In our inputs, that date was never more than about five days after the period. So a program that forgets bookings moved in from much later
> looked right.
>
> We added inputs with such moves and checked all answers to that task again. One answer from Haiku 5.5 and one from Sonnet 5 went from right to wrong. In four answers that were already wrong, we also found
> five more mistakes: three in Haiku 4.5's answers, and one in each newer model's. The first post's count of 665 for Haiku 4.5 is from before we found those three.
>
> | | Before | After |
> |---|---|---|
> | Wrong answers, Haiku 5.5 and Sonnet 5 | 49 and 65 | 50 and 66 |
> | Mistakes per wrong answer | 1.05 and 1.12 | 1.06 and 1.12 |
> | Wrong answers that pass the hardened tests | 17.2% and 13.3% | 17.3% and 13.7% |
>
> The other tasks' inputs may have gaps like this too. We haven't extended those.
