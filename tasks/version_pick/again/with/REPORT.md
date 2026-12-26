# version_pick

Rounds used: 1 of 3. At 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right solutions
pass on 40 of 40.

## Bugs that still get past (seeds of 40)

| Bug | targeted, 20 | hardened, 20 | either, 200 |
|---|---|---|---|
| below_with_a_stage | 11 | 20 | 0 |
| unfinished_under_below | 20 | 25 | 0 |
| parts_as_text | 6 | 10 | 0 |
| what_opens_unfinished_versions | 6 | 7 | 0 |
| builds_of_equal_versions, length_of_the_wait, parts_not_written | 0 | 0 | 0 |

At 50 inputs: below_with_a_stage 2 / 7, unfinished_under_below 9 / 12, parts_as_text 0 / 1 (targeted / hardened), the rest 0.

## Properties

`check`, all kind 1: shape and types; offered entries occur in the input, once each; the stated order of the list; the pick is
on offer; the pick is not lower than current.

`changes` and `compare`, all kind 3. Each input gets the first two changes and two of the others, drawn at random.

- rewritten: other spellings, new order, versions raised alike, days and wait shifted, limits restated. Same answer.
- nothing: ruled-out releases and loose limits added, days moved without crossing the wait. Same answer.
- twins: a second build of a release is on offer if the first is; the highest build is picked.
- fixes: a `V-fix` of today is on offer if `V` is, and takes the pick from `V`.
- limit: one more limit takes away exactly the releases that don't meet it.
- withdraw: withdrawn releases go, those equal to current stay.
- open: a `from` limit with an unfinished version lets in an unfinished release of a number that is on offer.
- switch: another current changes only who takes part and the withdrawn releases equal to it.
- line: a release in a new highest line is picked without current, and not with it.

For the reviewer: `limit` applies the added limit's own rule to the parent's output, and `nothing` and `rewritten` use the
spec's rules to choose changes without effect. None works out an answer from the input alone.

## What no allowed property catches

No bug of set A is out of reach. Deliberately not checked, because it would pin the pick: that the pick is the highest of the
right line, and that it is null exactly when nothing takes part. The changes test these only indirectly.

## Deviations

- Just before round 1 I meant to change the generator (more releases in different lines) and to draw `line` more often. The
  edit script did not start (`python` was not found), but the command went on and round 1 ran on the unchanged files. As
  it caught every bug, the files are final and the edit was left out. In the last measurement 31% of the generated inputs
  had releases on offer in more than one line, so bugs about choosing the line may need more inputs.
- `scratch/stats.py` ran the reference in `check.py` on generated and plain random inputs (6000 each), to measure the inputs
  and to test that the properties hold. Neither of the two files uses `check.py`. No wrong solution was run outside the
  round, and none was written.

I saw nothing of the project outside this folder, apart from the project instructions that were loaded into my context at the start.
