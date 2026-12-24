import sys

import pytest

from convgate import runner


@pytest.fixture
def run(tmp_path):
    def run(source, inputs, **options):
        path = tmp_path / "solution.py"
        path.write_text(source, encoding="utf-8")
        return runner.run(path, inputs, **options)

    return run


def values(results):
    return [result.value if result.error is None else "ERROR" for result in results]


@pytest.mark.parametrize("crash", ["1 / 0", "raise SystemExit(0)", "import os; os._exit(0)", "return {1, 2}"])
def test_a_crash_is_recorded_for_its_input_only(run, crash):
    source = f"def solve(data):\n    if data == 2:\n        {crash}\n    return data * 10\n"
    assert values(run(source, [1, 2, 3])) == [10, "ERROR", 30]


def test_a_timeout_is_recorded_for_its_input_only(run):
    source = "def solve(data):\n    while data == 2: pass\n    return data\n"
    results = run(source, [1, 2, 3], input_limit=1)
    assert values(results) == [1, "ERROR", 3]
    assert "timed out after 1 s" in results[1].error


def test_a_solution_that_always_hangs_is_given_up_on(run):
    results = run("def solve(data):\n    while True: pass\n", list(range(50)), input_limit=0.2)
    assert len(results) == 50 and all(result.error for result in results)
    assert [result.error for result in results[5:]] == [runner.NOT_RUN] * 45


def test_deaths_never_stop_the_run(run):
    results = run("import os\ndef solve(data):\n    if data < 8: os._exit(1)\n    return data\n", list(range(10)))
    assert values(results) == ["ERROR"] * 8 + [8, 9]


def test_a_result_the_parent_cannot_read_fails_that_input_only(run):
    source = "import sys\nsys.set_int_max_str_digits(0)\ndef solve(data): return 10 ** data\n"
    assert values(run(source, [1, 5000, 2])) == [10, "ERROR", 100]


def test_string_hashing_and_environment_are_fixed(run, monkeypatch):
    source = "import os\ndef solve(data): return [hash('a'), 'PYTHONPATH' in os.environ]"
    monkeypatch.setenv("PYTHONPATH", ".")
    one, two = values(run(source, [1])), values(run(source, [1]))
    assert one == two and one[0][1] is False


def test_printing_and_reading_do_not_corrupt_results(run):
    source = (
        "import os, sys\nprint('loading')\n"
        "def solve(data):\n"
        "    print('{\"value\": 99} \\u65e5 \\ud800', flush=True)\n"
        "    print('x' * 100000, file=sys.stderr)\n"
        "    os.write(1, b'{\"value\": 99}\\n')\n"
        "    os.system('echo 99')\n"
        "    return [data, sys.stdin.read()]\n"
    )
    assert values(run(source, [1, 2])) == [[1, ""], [2, ""]]


@pytest.mark.parametrize("number", ["nan", "inf", "-inf"])
def test_nan_and_infinity_are_errors(run, number):
    assert values(run(f"def solve(data): return [float('{number}')]", [1])) == ["ERROR"]


def test_types_survive_and_null_is_not_an_error(run):
    results = run("def solve(data): return [None, True, 1.0, 1, (1, 2)][data]", list(range(5)))
    assert [repr(value) for value in values(results)] == ["None", "True", "1.0", "1", "[1, 2]"]


def test_changing_the_input_changes_nothing_outside(run):
    inputs = [{"a": [1, 2]}, {"a": [3]}]
    results = run("def solve(data):\n    data['a'].clear()\n    return data\n", inputs)
    assert values(results) == [{"a": []}, {"a": []}]
    assert inputs == [{"a": [1, 2]}, {"a": [3]}]


@pytest.mark.parametrize("source", ["def solve(data) return 1", "import nothing_like_this", "x = 1", "exit()"])
def test_a_file_that_does_not_load_fails_every_input(run, source):
    results = run(source, [1, 2])
    assert len(results) == 2 and all("does not load" in result.error for result in results)


def test_the_solution_cannot_import_this_repo(run):
    assert "does not load" in run("import convgate", [1])[0].error


def test_the_command_is_replaceable_and_a_broken_one_is_not_blamed_on_the_solution(run):
    assert values(run("def solve(data): return data", [1], command=[*runner.LOCAL[:1], "-S", *runner.LOCAL[1:]])) == [1]
    with pytest.raises(RuntimeError):
        run("def solve(data): return data", [1], command=[sys.executable, "-c", "pass"])
