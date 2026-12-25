# Report s3b-right-3: more right solutions for seven tasks

## For the user

- Each of the seven tasks now has 4 right solutions: 2 for tuning the graders and 2 kept aside. 21 of the 28 are new.
- All 21 were right on all 3,000 truth inputs at the first scoring, and both graders pass them. None had to be corrected.
- I found no sentence in the seven specs that I read in a way the truth disagrees with. The solutions share one author, so
  this is weak evidence that the specs are clear.
- Six test files insisted that a task has exactly one solution, so they failed as soon as more were added. I changed one line
  in each. All seven test files pass now (340 tests).
- Nothing was downloaded, no paid call was made, nothing is committed.

## New solutions

| Task | `correct/tuning/` | `correct/kept/` |
|---|---|---|
| click_sessions | fill_back_then_fold | peel_off_sessions, session_class_bisect |
| trailing_stats | scan_all_samples | restart_segments, bisect_and_decimal |
| room_bookings | ask_every_day | lazy_generators, minutes_as_bits |
| irrigation_plan | minute_table | candidate_starts, free_capacity_segments |
| library_loans | open_day_list | whole_weeks_formula, lookup_by_date_text |
| rota_handover | minute_array | splice_covers_in, last_cover_first |
| grade_book | fractions_and_sorting | whole_hundredths, mark_records_and_heap |

## Deviations

- **Tests changed.** In `tests/test_<task>.py` of all tasks but click_sessions, `assert list(paths) == ["correct/tuning/<old>"]`
  became `assert "correct/tuning/<old>" in paths`, as click_sessions has it. The loop after it still scores every solution.
- **Two solutions replaced** after I opened the existing ones. Both were right, but too close to them: `sorted_diary_bisect`
  (room_bookings) became `minutes_as_bits`, and `heap_of_running_zones` (irrigation_plan) became `free_capacity_segments`.
  I had seen the existing solutions when I wrote these two; nothing was copied.
- I wrote the solutions for all seven tasks before opening any existing one, but I saw the file names of the existing ones
  when I listed the folders, and those names say the approach.
- A check of line lengths over all tasks' `correct/` folders showed me one file name from daily_z. A wildcard in the shared
  scratchpad also printed the start of another job's text file, with time zone numbers. Neither has to do with my tasks.
- For the form of this report I read the first 30 lines of `docs/briefs/s3a-a-report.md`, after all solutions but the two
  replacements were written. They hold test results and no mistakes made by a model.

## Decisions

- `ask_every_day` was first called `test_every_day`. I renamed it because pytest could take it for a test file.

## Open questions

- grade_book: `fractions_and_sorting` and the existing `remove_the_lowest` both use exact fractions and differ mainly in
  structure. The two kept ones are further apart. Is that enough difference for the tuning half?
