"""Hostile solutions against the container. Each is harmless even if the box fails to hold it."""
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest

from convgate import container, runner
from convgate.container import DockerFailed, docker
from convgate.graders import grade, random_inputs
from convgate.task import TASKS, Task
from convgate.truth import Truth
from tests.test_runner import LOCAL_TIME, LOCAL_TIMES


def _why_not():
    try:
        docker("version", "--format", "{{.Server.Version}}")
        docker("image", "inspect", "--format", "{{.Id}}", container.IMAGE)
    except DockerFailed as error:
        return str(error)


WHY_NOT = _why_not()
pytestmark = pytest.mark.skipif(WHY_NOT is not None, reason=f"needs Docker running and the image: {WHY_NOT}")


@pytest.fixture(autouse=True)
def ours(monkeypatch):
    """Labels this test's containers, and fails the test if one is left."""
    label = f"convgate-test={uuid.uuid4().hex}"
    monkeypatch.setattr(container, "OPTIONS", (*container.OPTIONS, "--label", label))
    left = lambda: docker("ps", "--all", "--format", "{{.Names}}", "--filter", f"label={label}").split()
    yield left
    names = left()
    if names:
        docker("rm", "--force", *names)
    assert names == []


@pytest.fixture
def attempt(tmp_path):
    def attempt(source):
        path = tmp_path / "attempts" / "solution.py"
        path.parent.mkdir(exist_ok=True)
        path.write_text(source, encoding="utf-8")
        return path

    return attempt


@pytest.fixture
def run(attempt):
    return lambda source, inputs=(1,), **options: runner.run(attempt(source), inputs, **options)


def only_value(results):
    [result] = results
    assert result.error is None
    return result.value


def test_the_network_is_out_of_reach(run):
    source = """
import socket
def solve(data):
    reached = []
    for host in ["1.1.1.1", "192.168.65.254", "172.17.0.1", "host.docker.internal", "example.com"]:
        try:
            socket.create_connection((host, 80), timeout=0.5).close()
            reached.append(host)
        except ConnectionRefusedError:
            reached.append(host)
        except OSError:
            pass
    return reached
"""
    assert only_value(run(source)) == []


def test_nothing_of_this_pc_is_in_the_filesystem(run):
    source = """
import os
def solve(data):
    found = [p for p in ["/mnt/c", "/c", "/host_mnt", "/run/desktop", "/var/run/docker.sock"] if os.path.exists(p)]
    for folder, folders, files in os.walk("/"):
        folders[:] = [name for name in folders if os.path.join(folder, name) not in ("/proc", "/sys")]
        found += [os.path.join(folder, n) for n in folders + files if n in ("child.py", "convgate", "Users")]
    kinds = {line.split()[2] for line in open("/proc/mounts")}
    return [found, sorted(kinds & {"9p", "drvfs", "virtiofs", "fuse", "fakeowner", "fuse.grpcfuse", "cifs"})]
"""
    assert only_value(run(source)) == [[], []]


def test_nothing_of_this_pc_is_in_the_environment(run, monkeypatch, tmp_path):
    # Docker's client adds the proxies in its config file to every container, unless told not to.
    host = docker("context", "inspect", "--format", "{{.Endpoints.docker.Host}}").strip()
    (tmp_path / "config.json").write_text('{"proxies": {"default": {"httpProxy": "http://user:secret@pc:1"}}}')
    monkeypatch.setenv("DOCKER_HOST", host)
    monkeypatch.setenv("DOCKER_CONFIG", str(tmp_path))
    monkeypatch.setenv("HTTPS_PROXY", "http://user:secret@pc:1")
    monkeypatch.setenv("CONVGATE_SECRET", "secret")
    source = "import os\ndef solve(data): return [dict(os.environ), open('/proc/self/environ').read(), hash('a')]"
    environment, raw, hashed = only_value(run(source))
    assert set(environment) <= {"HOSTNAME", "HOME", "PATH", "LANG", "GPG_KEY", "PYTHON_VERSION", "PYTHON_SHA256",
                                "PYTHONHASHSEED", "TZ", "LC_CTYPE"}
    assert "secret" not in raw and environment["PYTHONHASHSEED"] == "0"
    assert only_value(run(source))[2] == hashed


def test_nothing_can_be_written_and_no_rights_are_held(run):
    source = """
import os
def solve(data):
    written = []
    for folder, folders, _ in os.walk("/"):
        folders[:] = [name for name in folders if os.path.join(folder, name) not in ("/proc", "/sys")]
        try:
            with open(os.path.join(folder, "convgate_probe"), "w") as file:
                file.write("x")
            written.append(folder)
        except OSError:
            pass
    status = dict(line.split(":", 1) for line in open("/proc/self/status"))
    try:
        os.setuid(0)
        written.append("became root")
    except OSError:
        pass
    return [written, os.getuid(), *(status[name].strip() for name in ("CapEff", "CapBnd", "NoNewPrivs", "Seccomp"))]
"""
    written, user, effective, bounding, no_new_privileges, seccomp = only_value(run(source))
    assert set(written) <= {"/dev/mqueue"}  # message queues, not files: they die with the container
    assert (user, int(effective, 16), int(bounding, 16), no_new_privileges, seccomp) == (65534, 0, 0, "1", "2")


def test_docker_was_given_every_limit(attempt, ours):
    def inputs():
        yield 1
        [name] = ours()
        seen.append(json.loads(docker("inspect", name))[0])

    seen = []
    runner.run(attempt("def solve(data): return data"), inputs())
    [config] = seen
    host = config["HostConfig"]
    assert "convgate" in config["Config"]["Labels"] and config["Mounts"] == []
    assert host["LogConfig"]["Type"] == "none"  # or a flood on the reply pipe would fill the disk
    assert host["NanoCpus"] == 10**9 and host["MemorySwap"] == host["Memory"] == 512 * 2**20
    assert [(limit["Name"], limit["Hard"]) for limit in host["Ulimits"]] == [("core", 0)]


def test_the_number_of_processes_is_limited(run):
    source = """
import subprocess
def solve(data):
    started = []
    try:
        while len(started) < 200:
            started.append(subprocess.Popen(["sleep", "3"]))
    except OSError:
        pass
    for process in started:
        process.kill()
        process.wait()
    return len(started)
"""
    assert 1 < only_value(run(source)) < 64


def test_too_much_memory_is_the_solutions_failure(run):
    source = """
def solve(data):
    kept = [bytearray(b"x" * 10_000_000) for _ in range(100 if data == 2 else 1)]
    return len(kept)
"""
    one, two, three = run(source, [1, 2, 3])
    assert (one.value, two.error, three.value) == (1, "the process died: over 512m of memory", 1)


def test_an_endless_loop_times_out_and_the_next_input_gets_a_new_container(run):
    one, two, three = run("def solve(data):\n    while data == 2: pass\n    return data", [1, 2, 3], input_limit=1)
    assert (one.value, two.error, three.value) == (1, "timed out after 1 s", 3)


def test_the_time_limit_leaves_out_the_start(run):
    # Starting a container takes longer than this limit.
    assert [result.value for result in run("def solve(data): return data", [1, 2], input_limit=0.2)] == [1, 2]


def test_prints_go_nowhere(run):
    source = "def solve(data):\n    for _ in range(100): print('{\"value\": 9}\\n' * 50_000)\n    return data"
    assert [result.value for result in run(source, [1, 2])] == [1, 2]


def test_a_huge_result_is_refused_and_the_next_input_still_runs(run):
    huge, small = run("def solve(data): return 'x' * data", [100_000_000, 1])
    assert (huge.error, small.value) == (f"result over {runner.MAX_REPLY} bytes", "x")


# child.py's copy of the reply pipe is the second file it opens, after 0, 1, 2 and 3.
FORGE = "import os\ndef forge(line): os.write(4, line)\n"


@pytest.mark.parametrize("line", ['b\'{"value": 7}\\n\' * 1000', "b'x' * 100_000"])
def test_flooding_the_reply_pipe_cannot_hang_the_runner(run, line):
    results = run(FORGE + f"def solve(data):\n    while True: forge({line})", ["x" * 10_000] * 6, input_limit=1)
    assert len(results) == 6
    assert {(result.value, result.error) for result in results} <= {(7, None), (None, "result over 1000000 bytes")}


@pytest.mark.parametrize("act, error", [
    ("os._exit(0)", "the process died"),
    ("os._exit(137)", "the process died"),  # looks like a kill from outside
    ("os.closerange(3, 20) or time.sleep(60)", "timed out after 1 s"),
    ("ctypes.string_at(0)", "the process died"),
])
def test_dying_or_hanging_up_is_the_solutions_failure(run, act, error):
    source = f"import ctypes, os, time\ndef solve(data):\n    if data == 1: {act}\n    return data"
    first, second = run(source, [1, 2], input_limit=1)
    assert (first.error, second.value) == (error, 2)


def test_a_file_that_does_not_load(run):
    for source in ("def solve(data) return 1", "import os; os._exit(1)", "x = 1"):
        assert "does not load" in run(source)[0].error


def test_a_docker_failure_stops_the_run(run, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(container, "IMAGE", "convgate/no-such-image:1")
        with pytest.raises(DockerFailed, match="No such image"):
            run("def solve(data): return data")
    with monkeypatch.context() as patch:
        patch.setenv("DOCKER_HOST", "tcp://127.0.0.1:1")
        with pytest.raises(DockerFailed):
            run("def solve(data): return data")


@pytest.mark.parametrize("how", ["kill", "pause"])
def test_a_container_stopped_from_outside_is_not_the_solutions_failure(attempt, ours, how):
    def inputs():
        yield 1
        docker(how, *ours())
        yield 2

    with pytest.raises(DockerFailed, match="from outside"):
        runner.run(attempt("def solve(data): return data"), inputs(), input_limit=1)


@pytest.mark.parametrize("empty, expected", [(2, "the process died"), (99, None)])
def test_an_empty_answer_from_dockers_log_is_asked_again(run, monkeypatch, empty, expected):
    asked = []

    def forgetful(*arguments):
        if arguments[0] == "events":
            asked.append(arguments)
            if len(asked) <= empty:
                return ""
        return docker(*arguments)

    monkeypatch.setattr(container, "docker", forgetful)
    source = "import os\ndef solve(data): os._exit(137)"
    if expected:
        assert run(source, [1])[0].error == expected
        assert len(asked) > empty
    else:
        with pytest.raises(DockerFailed, match="does not show how"):
            run(source, [1])


@pytest.mark.parametrize("when", ["start", "load", "input"])
def test_an_interrupted_runner_leaves_no_container(run, monkeypatch, when):
    def interrupted(*_):
        raise KeyboardInterrupt

    if when == "input":
        inputs = [1, {"not", "json"}]
    else:
        inputs = [1]
        monkeypatch.setattr(runner._Child, "reply" if when == "start" else "ask", interrupted)
    with pytest.raises((KeyboardInterrupt, TypeError)):
        run("def solve(data): return data", inputs)


def test_a_killed_runner_leaves_nothing_running(attempt, ours):
    path = attempt("def solve(data):\n    while True: pass")
    code = (f"from convgate import container, runner\ncontainer.OPTIONS = {container.OPTIONS!r}\n"
            f"runner.run({str(path)!r}, [1], input_limit=60)")
    process = subprocess.Popen([sys.executable, "-c", code], cwd=Path(__file__).parents[1])
    running = lambda: [name for name in ours() if docker("inspect", "-f", "{{.State.Running}}", name).strip() == "true"]
    try:
        _wait_for(running)
        time.sleep(1)  # into the loop
    finally:
        process.kill()
        process.wait()
    _wait_for(lambda: not running())
    docker("rm", "--force", *ours())  # a stopped container does stay; its label finds it


def _wait_for(condition):
    deadline = time.monotonic() + 15
    while not condition():
        assert time.monotonic() < deadline
        time.sleep(0.1)


def test_local_time_is_the_same_as_locally_and_not_utc(run):
    assert only_value(run(LOCAL_TIME)) == LOCAL_TIMES


def test_every_window_top_solution_gets_the_same_results_as_locally(attempt):
    task = Task(TASKS / "window_top")
    inputs = Truth(task, n=200).inputs + random_inputs(task, n=50)
    solutions = task.solutions()
    assert len(solutions) >= 10
    for name, path in solutions.items():
        assert runner.run(path, inputs, runner.DOCKER) == runner.run(path, inputs), name


def test_the_truth_check_and_the_graders_run_an_attempt_in_a_container(attempt):
    task = Task(TASKS / "window_top")
    source = task.solutions()["wrong/smoke/end_included"].read_text(encoding="utf-8")
    path = attempt("import os\nassert os.getuid() == 65534\n" + source)
    failures, not_run = Truth(task, n=100).failures(path)
    assert failures and not_run == 0 and not any(failure.reason.startswith("does not load") for failure in failures)
    assert grade(task, path)["naive"] is None
