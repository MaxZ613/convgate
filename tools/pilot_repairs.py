"""Evidence for docs/pilot-result.md, round 3. Not for authors of sets A and B or of the graders.

rules.md section 4: does changing only how one convention is handled fix at least one failure? Each repair is made on a
copy of a pilot attempt and run in Docker.

    .venv/Scripts/python.exe tools/pilot_repairs.py [task ...]
"""
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from convgate import pilot
from convgate.task import TASKS, Task
from convgate.truth import Truth
R = [
 ("invoice_run","04","discounts rounded to 0.01 of a cent, then cut off",[('volume_discount.quantize(Decimal("0.01")','volume_discount.quantize(Decimal("1")'),('customer_discount_amount.quantize(Decimal("0.01")','customer_discount_amount.quantize(Decimal("1")')]),
 ("invoice_run","04","tax rounded to 0.01 of a cent, then cut off",[('                tax_amount = tax_amount.quantize(Decimal("0.01")','                tax_amount = tax_amount.quantize(Decimal("1")'),('(-tax_amount).quantize(Decimal("0.01")','(-tax_amount).quantize(Decimal("1")')]),
 ("loan_schedule","05","interest days from the payment date, not the due date",[("        prev_payment_date = payment_date","        prev_payment_date = due_date")]),
 ("loan_schedule","05","interest rounded to 0.01 of a cent, then cut off",[('Decimal(360)).quantize(Decimal("0.01")','Decimal(360)).quantize(Decimal("1")')]),
 ("loan_schedule","05","regular part keeps fractions, not rounded down",[('Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)','Decimal(count)).to_integral_value(rounding="ROUND_FLOOR")')]),
 ("loan_schedule","02","last payment doesn't take the rest",[("principal_part = min(Decimal(regular_principal), balance)","principal_part = balance if payment_num == count else min(Decimal(regular_principal), balance)")]),
 ("loan_schedule","01","interest added to the balance",[("        balance += interest\n","")]),
 ("shift_pay","03","employees ordered by length first",[("key=lambda x: (len(x), x)","key=lambda x: x")]),
 ("shift_pay","07","employees ordered by length first",[("key=lambda x: (len(x), x)","key=lambda x: x")]),
 ("shift_pay","07","holiday decided by the day the piece starts",[('                    if on_holiday:','                    if current_minute.strftime("%Y-%m-%d") in holidays:')]),
 ("shift_pay","07","break rule applied to the part in the week",[("if total_shift_minutes > break_after:","if end_utc - start_utc > timedelta(minutes=break_after) and shift_end_site == end_utc + utc_offset:")]),
 ("shift_pay","06","overtime extra even if night is higher",[("                    extra_percent = overtime_percent\n","                    extra_percent = max(overtime_percent, night_percent if is_night else 0)\n")]),
 ("cohort_retention","07","events tied with the start are not returns",[("        returns = [e for e in activity_events if parse_time_to_utc(e[\"at\"]) > start_utc]","        returns = [e for e in activity_events if e is not start_event]")]),
 ("cohort_retention","05","retained counted when the day isn't observed, and per event",[("        for return_time in activity_events[1:]:","        for return_time in {int((t - start_time).total_seconds() // 86400): t for t in activity_events[1:] if start_time + timedelta(days=int((t - start_time).total_seconds() // 86400) + 1) <= obs_end}.values():")]),
 ("cohort_retention","05","empty cohorts left out",[("    cohort_dates = sorted(cohorts.keys())","    cohort_dates = [min(cohorts) + timedelta(days=7 * i) for i in range((max(cohorts) - min(cohorts)).days // 7 + 1)]")]),
 ("sensor_rollup","01","no limit on filling",[("                    if interval_values[j] is None:\n                        fill_count","                    if j not in interval_readings:\n                        fill_count")]),
 ("sensor_rollup","02","no limit on filling, even at 0",[("interval_values[j] is None:\n                j -= 1","not intervals_data[j]:\n                j -= 1"),("fill_count <= max_fill","fill_count < max_fill")]),
 ("sensor_rollup","09","a gap longer than the limit isn't filled at all",[("if fill_count <= max_fill and fill_end < count:","if True:"),("range(fill_start, fill_end):","range(fill_start, min(fill_end, fill_start + max_fill)):")]),
 ("season_table","02","tied places not added up",[("                if place - 1 < len(points_list):\n                    base_points = points_list[place - 1]\n                else:\n                    base_points = 0\n","                base_points = sum(points_list[place - 1:place - 1 + len(group)])\n")]),
 ("season_table","05","results lost when disqualifications exceed `best`",[("dropped = non_disqs[remaining_slots:] if remaining_slots >= 0 else []","dropped = non_disqs[max(0, remaining_slots):]")]),
 ("season_table","07","disqualifications above `best` cut results from the end",[("num_to_select = best - len(disqs)","num_to_select = max(0, best - len(disqs))")]),
 ("season_table","04","lowest results count (sort reversed twice)",[("reverse=False","reverse=True"),(".date()), reverse=True)\n        \n        # Select","), reverse=True)\n        others.sort(key=lambda r: r[\"day\"], reverse=True); others.sort(key=lambda r: -r[\"points\"])\n        \n        # Select")]),
]
box = Path(tempfile.mkdtemp(prefix="convgate-"))
if len(sys.argv) > 1:
    R = [r for r in R if r[0] in sys.argv[1:]]
truths = {t: Truth(Task(TASKS / t)) for t in {r[0] for r in R}}
def one(i):
    task, number, what, edits = R[i]
    source = TASKS / task / "attempts" / "pilot" / pilot.OLDER / f"{number}.py"
    code = source.read_text(encoding="utf-8")
    for a, b in edits:
        assert a in code, (task, number, a)
        code = code.replace(a, b)
    folder = box / str(i) / "attempts"; folder.mkdir(parents=True, exist_ok=True)
    (folder / "fixed.py").write_text(code, encoding="utf-8")
    before = {failure.index for failure in truths[task].failures(source)[0]}
    after = {failure.index for failure in truths[task].failures(folder / "fixed.py")[0]}
    return f"{task:<17} {number} wrong {len(before):>4} -> {len(after):>4}, fixed {len(before - after):>4}, new {len(after - before):>4}  {what}"
with ThreadPoolExecutor(4) as pool:  # containers
    for line in pool.map(one, range(len(R))):
        print(line, flush=True)
