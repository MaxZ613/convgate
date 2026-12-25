# Labels for you to check

261 different bugs; all three sortings agree on 214 of them.

## A. 20 drawn at random from those 214

Does the code break the rule as described, and is it another rule (convention), a slip (logic) or a crash?

1. **bus timetable**, after midnight moved a day too far (logic; solutions 07)
   - The spec: on the service day 2024-05-03, 25:10 is ten past one in the night of 2024-05-04
   - The code: for a service time of 24:00 or later the code moves on to the next day but keeps the 24 hours in the time as well, so the departure is placed a day too late

2. **cohort retention**, offset read without its sign (logic; solutions 02)
   - The spec: The UTC time is the time written minus the offset, written +HH:MM or -HH:MM
   - The code: the sign is cut off before the offset is read, so the first digit is taken for the sign: +02:00 is read as -2 hours and -12:00 as -2 hours

3. **daily z**, baseline reaches past lookback (convention; solutions 02)
   - The spec: Days with no events are left out of the baseline: they do not count as 0, and no earlier day takes their place.
   - The code: goes further back until it has found `lookback` days with events, so earlier days take the place of empty ones; with too few such days it runs back past the first possible date and crashes

4. **field parser**, append without items makes an empty key (convention; solutions 01, 02, 03, 04, 07, 08, 09, 10)
   - The spec: If the line has no items, += changes nothing
   - The code: += without items on a key that the section doesn't have makes the key, with an empty list

5. **grade book**, missing due today counts as 0 (convention; solutions 01, 02, 03, 04, 05, 06, 07, 08, 09, 10)
   - The spec: Missing work counts as a mark of 0 points if the assignment was due before `as_of`. If it is due on `as_of` or later, it is left out for that student.
   - The code: missing work that is due on `as_of` itself already counts as 0 points

6. **irrigation plan**, runs with same start overwritten (logic; solutions 06)
   - The spec: At no time do the running zones draw more than `max_flow` together.
   - The code: runs are stored under their start minute, so of two runs with the same start only the last is remembered when the flow is added up

7. **irrigation plan**, skipped in placing order (convention; solutions 01, 03, 06)
   - The spec: `skipped` holds the names of the skipped zones, in the order of `zones`.
   - The code: the skipped zones are listed in the order in which zones are placed (due day, then run time)

8. **irrigation plan**, starts after earlier runs end (convention; solutions 01, 02, 03, 04, 06, 07, 08, 10)
   - The spec: A zone starts at the earliest minute that is not before the start of any zone already placed, as long as `max_zones` and `max_flow` allow it.
   - The code: a zone starts only when all zones placed before it have ended, so zones never run at the same time

9. **loan schedule**, interest added to balance (convention; solutions 02, 03, 04, 05, 09, 10)
   - The spec: Interest is never added to the balance.
   - The code: the interest of each payment is added to what is still owed

10. **port rules**, highest rule number named (convention; solutions 07)
   - The spec: The rule given for a range is the one that decides the most open ports in it.
   - The code: it gives the highest rule number that decides any port in the range, however few

11. **rating update**, current period away not counted (convention; solutions 02)
   - The spec: doesn't take part for more than `grace` periods in a row loses `decay` points in each period after the first `grace` of that row
   - The code: the period that is being worked out isn't counted as a period away, so the loss starts one period late

12. **rating update**, equal games share first place (logic; solutions 04)
   - The spec: the first `pair_limit` are rated and the others are not
   - The code: a game's place in the list of its pair is looked up by its content, so a game with the same players and result as an earlier one gets the earlier one's place and is rated beyond the limit

13. **rating update**, low rating raised to floor (convention; solutions 02, 03, 04, 05, 06, 07, 08, 09, 10)
   - The spec: The loss stops at `floor`, and a rating that is already at or below `floor` doesn't change
   - The code: a rating already below `floor` is raised to `floor` when the player stays away

14. **room bookings**, crash on month without the day (crash; solutions 08, 09, 10)
   - The spec: In a month that has no such day, the series has no date.
   - The code: stepping to a month that doesn't have the day (such as from 31 January to February) ends in an exception

15. **sensor rollup**, long gap not filled at all (convention; solutions 05)
   - The spec: At most `max_fill` intervals in a row are filled. Any further intervals up to the next one with readings have no value
   - The code: a gap longer than `max_fill` isn't filled at all, instead of filling its first `max_fill` intervals

16. **shift pay**, overtime left out of paid minutes (convention; solutions 05)
   - The spec: `paid_minutes` counts all paid minutes of the week
   - The code: `paid_minutes` leaves out the overtime minutes

17. **shift pay**, shift all in week of its start (convention; solutions 08)
   - The spec: Every minute of work belongs to the day and the week in which it is worked, so a shift that runs past midnight can add to ... two weeks
   - The code: a shift counts as a whole for the week in which it starts

18. **trailing stats**, rank counts flagged values (convention; solutions 09)
   - The spec: In the windows of later samples, a flagged sample is a missing one.
   - The code: still ranks a sample against the values of flagged samples in its window

19. **trailing stats**, samples at the restart left out (convention; solutions 02, 05, 06, 08, 09)
   - The spec: Samples taken at the very time of a restart don't count as taken before it.
   - The code: leaves samples taken at the very time of the restart out of later windows, as if they were taken before it

20. **uptime report**, module not available (crash; solutions 06)
   - The spec: Use Python 3.13 and its standard library only.
   - The code: It uses the extra package dateutil, which isn't there, so it doesn't start.

## B. 7 on which the two reviewers differ

The kind given is what two of the three say.

21. **bus timetable**, every service day taken for today (logic; solutions 09, 10)
   - The spec: Service times count from the start of that day
   - The code: the service day is left out when the time is compared with now, so a departure of any other day is treated as if it were today's

22. **bus timetable**, tomorrow window counted from midnight (logic; solutions 06)
   - The spec: A departure is on the board if its expected time is later than now and at most within minutes after now
   - The code: a departure of tomorrow's service day is on the board if its time is at most `within` minutes after a midnight (for running trips the one that ends tomorrow, for cancelled ones the one that starts it), not after now

23. **field parser**, empty quoted item before a space left out (logic; solutions 06)
   - The spec: "" is an item, the empty string
   - The code: an empty quoted item is left out if a space stands between it and the next comma

24. **rating update**, first absence counted from second period (logic; solutions 02, 08)
   - The spec: A player with a rating who doesn't take part for more than `grace` periods in a row
   - The code: -1 stands both for 'never played' and for 'last played before the first period', so for a player away from the start the count begins again in the second period

25. **rating update**, worth from own missing rating (logic; solutions 07)
   - The spec: Each is worth the opponent's rating at the start of the period
   - The code: takes the rating of the player who has none instead of the opponent's: it counts as 0, or the code stops with an error, depending on who is named first

26. **shift pay**, one entry per day worked (logic; solutions 06)
   - The spec: one for each employee and week with at least one paid minute
   - The code: the entry of a week is repeated for every day of that week with work

27. **trailing stats**, rank one too low (logic; solutions 03)
   - The spec: [The values] are put in order from highest to lowest and get the places 1, 2, 3 and so on.
   - The code: counts the places one behind: the second value still gets place 1, the third place 2, and so on

## C. 40 on which both reviewers changed what the labeller said

The kind given is the reviewers'.

28. **bus timetable**, cancelled taken for no update (convention; solutions 01, 03)
   - The spec: delay is null if it is cancelled; expected is null for a cancelled departure
   - The code: an update with the delay null is treated as if there were no update, so the cancelled departure is shown as running on time

29. **click sessions**, average cut off (convention; solutions 03, 05)
   - The spec: rounded to the nearest whole second. A half is rounded up.
   - The code: the average is cut off, not rounded: a misplaced bracket rounds the number of sessions (already whole) and not the average

30. **click sessions**, pings and leaves dropped (convention; solutions 06)
   - The spec: Removed clicks play no part in the sessions. [Only repeated clicks are removed.]
   - The code: while removing repeated clicks it also throws away every ping and leave, so its own code for them never runs

31. **cohort retention**, first listed activity taken for the start (convention; solutions 07)
   - The spec: Every activity event except the start is a return
   - The code: of the activity events, the first one in the list is left out as the start, though the list is in no particular order; the real start can then count as a return and a real return is lost

32. **cohort retention**, first listed closing event ends observation (convention; solutions 03, 05, 06, 07)
   - The spec: A user is observed until observed_until, or until the user's earliest event with a type in closing_types if that is earlier
   - The code: the search stops at the first closing event in the list, which is in no particular order, so a later closing event can end the observation

33. **field parser**, doubled quote taken for a mistake (convention; solutions 05, 07, 09)
   - The spec: Between them, two double quotes in a row stand for one double quote
   - The code: in the last item of a line, a doubled quote that is not at the start of the quoted text makes the line an error

34. **field parser**, quote mistake taken for no items (convention; solutions 04)
   - The spec: A line with an error has no effect at all, and errors holds its number
   - The code: when the code finds a misplaced or unclosed quote it goes on as if the line had no items: the key is removed and no error is reported

35. **field parser**, space before quoted item makes quote misplaced (convention; solutions 04, 05, 08)
   - The spec: Spaces at the start and end of each item are removed; an item that starts with a double quote is quoted
   - The code: a space before the opening quote counts as text of the item, so for the usual key = "a" the quote is seen as misplaced and the line as one without items

36. **grade book**, result capped at 10 percent (convention; solutions 02)
   - The spec: A result above 100 percent is set to 100 percent.
   - The code: the result is in tenths of a percent there but is limited to 100, so nothing gets above 10 percent

37. **irrigation plan**, jumps past first free minute (convention; solutions 08)
   - The spec: Each zone starts at the earliest minute that meets all conditions.
   - The code: if a zone doesn't fit, the next start tried is when the last of the running zones ends, not the first

38. **loan schedule**, first period has no days (convention; solutions 08)
   - The spec: The period of the first payment runs from start to first_due.
   - The code: the first payment's period runs from its due date to the same due date, so it has 0 days and no interest

39. **loan schedule**, search back never runs (convention; solutions 04)
   - The spec: If the next working day is in another calendar month than the due date, the payment date is the last working day before the due date instead.
   - The code: the search for the last working day starts at the end of the month before and stops at once, so the due date itself is used although it is not a working day

40. **port rules**, search for next range never ends (crash; solutions 01)
   - The spec: If two ranges with the same limit follow each other with a short gap between them, they are listed as one range.
   - The code: if the port after a range or gap is open with another limit, the search for a range to join starts again at the same port, forever

41. **rating update**, absence count starts below zero (convention; solutions 04)
   - The spec: A player with a rating who doesn't take part for more than `grace` periods in a row
   - The code: the count of periods away starts at -1, so a player who hasn't played since the start (or since the first rating) begins to lose points one period late

42. **rating update**, games of two unrated players used (crash; solutions 06)
   - The spec: Neither are games in which both players have no rating at the start of the period [rated]
   - The code: a game between two players without a rating is treated as a game to collect; there is no rating to take its worth from, so the code stops with an error

43. **rating update**, only rated games count as play (convention; solutions 03)
   - The spec: A player takes part in a period by playing at least one game in it, rated or not. A forfeited game counts as played for its winner
   - The code: the code lists who took part as the spec says, but never uses that list; only a rated game against a rated opponent counts as play

44. **rating update**, win and loss swapped in worth (convention; solutions 07, 10)
   - The spec: plus 400 for a win and minus 400 for a loss
   - The code: a player without a rating gets 400 less for a win and 400 more for a loss: the test looks at whether the opponent won

45. **room bookings**, blocked by holds id and length (crash; solutions 06)
   - The spec: For a refused one, [`blocked_by`] is the id of the series of the booking it clashed with.
   - The code: puts the id together with the length of the booking in `blocked_by`, not the id alone

46. **room bookings**, blocked by is a time (crash; solutions 04)
   - The spec: For a refused one, [`blocked_by`] is the id of the series of the booking it clashed with.
   - The code: puts the start time of the other booking in `blocked_by`, not the id of its series

47. **room bookings**, monthly every ignored (convention; solutions 08, 09)
   - The spec: A monthly series has a date ... in the month of `first` and in every `every`-th month after that one.
   - The code: gives a monthly series a date in every month, whatever `every` says

48. **room bookings**, refused bookings block too (convention; solutions 09)
   - The spec: A booking is granted if it clashes with none of the bookings granted before it.
   - The code: puts refused bookings on the list of granted ones too, so they get in the way of later bookings

49. **room bookings**, series ends at month without the day (convention; solutions 04)
   - The spec: In a month that has no such day, the series has no date.
   - The code: a monthly series stops for good at the first month that doesn't have the day, though the code's comment says it skips that month

50. **room bookings**, start of a move kept for later dates (convention; solutions 10)
   - The spec: All bookings that are not moved start at `start`.
   - The code: after a moved date, the later dates of the series start at the time of that move too, because it overwrites the start of the series

51. **room bookings**, weekly every ignored (convention; solutions 01, 07)
   - The spec: A weekly series has a date ... in the calendar week that holds `first` and in every `every`-th calendar week after that one.
   - The code: gives a weekly series dates in every week, whatever `every` says

52. **rota handover**, float hours rounded up (convention; solutions 01, 02, 03, 04, 05, 06, 07, 08, 09, 10)
   - The spec: The points of each stretch are rounded up to a whole number.
   - The code: It adds up hours as inexact decimal numbers, so a sum that should be a whole number can come out a tiny bit higher and is rounded up to one point too many.

53. **rota handover**, vacant start left out (convention; solutions 07)
   - The spec: `stretches` covers the whole reported time. `person` is null if nobody is on call.
   - The code: If nobody is on call when the report starts, that first stretch is left out.

54. **sensor rollup**, filled interval restarts the count (convention; solutions 02, 03, 06, 07, 08, 09, 10)
   - The spec: At most `max_fill` intervals in a row are filled
   - The code: an interval that was just filled is taken for one with readings of its own, so the count starts again and a gap is filled beyond the limit

55. **shift pay**, overtime paid twice (convention; solutions 02)
   - The spec: The first `weekly_limit` of them are regular time and all later ones are overtime
   - The code: overtime minutes are paid once as regular minutes and then again as overtime

56. **shift pay**, whole shift in both weeks (convention; solutions 09)
   - The spec: Every minute of work belongs to the day and the week in which it is worked
   - The code: a shift across the start of a week is counted as a whole in both weeks

57. **stock expiry**, refused order takes stock (convention; solutions 02, 05, 09)
   - The spec: An order for more units than all these batches hold together is turned down. It takes nothing from stock.
   - The code: takes the units out of the batches first, then finds that they aren't enough and reports the order as turned down, but never puts the units back

58. **survey scale**, exact score shown (convention; solutions 04)
   - The spec: The score shown is the exact score rounded to a whole number, with an exact half rounded up.
   - The code: It works out the rounded score and uses it for the band, but then shows the score that isn't rounded.

59. **survey scale**, inexact mean of answers (convention; solutions 04, 10)
   - The spec: Each missing answer in the scale is replaced by the mean of the person's item scores. The mean and the variance are those of the exact scores, given as fractions in lowest terms.
   - The code: It works out the mean that replaces a missing answer as an inexact decimal number, so the score is no longer exact, and neither are the mean and the variance made from it.

60. **survey scale**, inexact mean stops the code (crash; solutions 01, 02, 05, 06, 07, 08, 09)
   - The spec: Each missing answer in the scale is replaced by the mean of the person's item scores. The mean and the variance are those of the exact scores, given as fractions in lowest terms.
   - The code: It works out the mean that replaces a missing answer as an inexact decimal number, so the score is no longer exact. The step that makes a fraction of it then stops with an error.

61. **survey scale**, scales missing without sheets (convention; solutions 04)
   - The spec: `scales` has one entry per scale, in the order in which the scales first appear in `items`.
   - The code: It collects the scales while it scores people, so without any sheets the list of scales is empty.

62. **trailing stats**, mean cut off instead of rounded (convention; solutions 08)
   - The spec: The mean is rounded to the nearest whole number.
   - The code: applies the rounding to the number of values instead of to the mean, because of a missing pair of brackets, and then cuts off the decimals (2.9 gives 2)

63. **trailing stats**, negative mean always rounded down (convention; solutions 06)
   - The spec: The mean is rounded to the nearest whole number. If it is exactly halfway between two whole numbers, it is rounded to the one closer to zero.
   - The code: rounds every negative mean that isn't whole down (-2.1 gives -3): it takes the whole number below where its own comparisons need the one above

64. **version pick**, below check never reached (convention; solutions 01)
   - The spec: `below`: If `V` has no stage, unfinished versions with the same number as `V` don't meet the limit either.
   - The code: It accepts every version that is lower than `V` before it comes to the check for unfinished versions, so that check never does anything.

65. **version pick**, picks lowest build (convention; solutions 01, 03)
   - The spec: Of releases with equal versions, the one with the highest `build` is picked.
   - The code: It picks the one with the lowest build.

66. **version pick**, stages sorted by name (convention; solutions 07)
   - The spec: Versions with the same number are ordered by stage: `preview`, `beta`, `rc`, no stage, `fix`.
   - The code: When it sorts the releases, it compares the names of the stages by the alphabet. If one of them has no stage, it stops with an error.

67. **version pick**, version order undone (convention; solutions 08)
   - The spec: `offered` lists all releases on offer, highest version first.
   - The code: It sorts by version and then once more by build, which undoes the first sorting. With nothing installed, the pick is then taken from the line of the first release in that list and not from the highest line.
