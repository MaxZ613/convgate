"""The locked-down Docker container that model-written code runs in. runner.py starts child.py inside one.

Every container is called convgate-<random> and labelled convgate, so `docker ps -a --filter label=convgate` finds any
that outlived a runner that was itself killed. Only the container this object created is ever stopped or removed.
"""
import os
import subprocess
import uuid
from datetime import datetime, timedelta
from pathlib import Path

IMAGE = "python:3.13-slim@sha256:493c6c74ffc9a9c235ac232846b1fef2820e08dcdf3ac3218b31a9ca074ff66d"
LABEL = "convgate"

# What every solution's process gets, locally and in a container, so that verdicts don't depend on whose PC runs them.
# The hash seed fixes the order of sets. The time zone is on purpose not UTC: a solution that wrongly uses the machine's
# local time would look right on a machine set to UTC. This name works on Windows too, but only from 1970 on, and
# summer time differs by some weeks a year from 1970 to 1986.
FIXED_ENV = {"PYTHONHASHSEED": "0", "TZ": "EST5EDT"}
MEMORY = "512m"
DOCKER_LIMIT = 60  # seconds for one docker command
EVENT_TRIES = 10

# The docker client passes on proxy settings from its own config file. A name without a value takes them out again.
PROXIES = ("HTTP_PROXY", "HTTPS_PROXY", "FTP_PROXY", "NO_PROXY", "ALL_PROXY")
PROXIES += tuple(name.lower() for name in PROXIES)

OPTIONS = (
    "--interactive", "--pull", "never", "--label", LABEL,
    "--network", "none", "--read-only", "--ipc", "none",  # no mounts; ipc none also takes away a writable /dev/shm
    "--user", "65534:65534", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
    "--memory", MEMORY, "--memory-swap", MEMORY, "--cpus", "1", "--pids-limit", "64", "--ulimit", "core=0",
    "--log-driver", "none",  # otherwise Docker keeps everything written to the reply pipe on disk
    *(word for name, value in FIXED_ENV.items() for word in ("--env", f"{name}={value}")),
    *(word for name in PROXIES for word in ("--env", name)),
)


class DockerFailed(RuntimeError):
    """Docker's fault or ours, never the solution's. It stops the run."""


def client_options():
    """For Popen: the proxy names must be unset, and Ctrl-C must not kill a client halfway through a job."""
    env = {name: value for name, value in os.environ.items() if name.upper() not in PROXIES}
    if os.name == "nt":
        return {"env": env, "creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"env": env, "start_new_session": True}


def docker(*arguments):
    """Output of one docker command."""
    try:
        client = subprocess.Popen(
            ["docker", *arguments], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace", **client_options(),
        )
    except OSError as error:
        raise DockerFailed(f"could not run docker: {error}") from None
    try:
        output, errors = client.communicate(timeout=DOCKER_LIMIT)
    except BaseException as error:
        try:
            client.communicate(timeout=10)  # let a half-done create finish, so that its container can be removed
        except subprocess.TimeoutExpired:
            client.kill()
        if isinstance(error, subprocess.TimeoutExpired):
            raise DockerFailed(f"docker {arguments[0]} took over {DOCKER_LIMIT} s") from None
        raise
    if client.returncode:
        raise DockerFailed(f"docker {arguments[0]} failed: {errors.strip()[:500]}")
    return output


class Container:
    def __init__(self):
        self.name = f"convgate-{uuid.uuid4().hex}"
        self.command = ("docker", "start", "--attach", "--interactive", self.name)
        source = Path(__file__).with_name("child.py").read_text(encoding="utf-8")
        try:
            docker("create", "--name", self.name, *OPTIONS, IMAGE, "python", "-s", "-P", "-B", "-c", source)
        except BaseException:
            try:
                self.remove()
            except DockerFailed:
                pass  # the first error says more
            raise

    def why_lost(self, reason, client, patience):
        """Why the solution was lost, given what the pipes looked like. Raises DockerFailed if it wasn't its fault.

        `patience` is how long the client, which ends just after its container, gets to end.
        """
        try:
            client.wait(patience)
        except subprocess.TimeoutExpired:
            pass
        status, out_of_memory, created, finished = self._inspect(
            "{{.State.Status}} {{.State.OOMKilled}} {{json .Created}} {{json .State.FinishedAt}}"
        ).replace('"', "").split()
        if status == "running" and client.poll() is None:
            return reason  # it is looping, or it closed its reply pipe
        if status == "exited" and out_of_memory == "true":
            return f"the process died: over {MEMORY} of memory"
        if status == "exited" and "kill" not in self._events(created, finished):
            return reason  # it ended by itself, whatever its exit code
        raise DockerFailed(f"container {self.name} was stopped or lost from outside: {status}")

    def _events(self, created, finished):
        """What Docker logged about this container, which has ended.

        Times are the container's own, because Docker's clock can differ from this PC's. A kill can be logged just after
        the end it caused, hence the extra second. About 1 answer in 20 comes back empty although the events are there
        (measured on Docker 29.10), so an answer only counts if it holds the end itself, "die".
        """
        until = datetime.fromisoformat(finished[:19]) + timedelta(seconds=2)  # the fraction is cut off
        for _ in range(EVENT_TRIES):
            events = docker("events", "--since", created, "--until", f"{until.isoformat()}Z",
                            "--filter", f"container={self.name}", "--format", "{{.Action}}").split()
            if "die" in events:
                return events
        raise DockerFailed(f"docker events does not show how container {self.name} ended")

    def start_error(self):
        return self._inspect("{{.State.Error}}").strip()

    def _inspect(self, template):
        return docker("inspect", "--format", template, self.name)

    def remove(self):
        """Kills whatever runs in it, too."""
        try:
            docker("rm", "--force", "--volumes", self.name)
        except DockerFailed as error:
            if "No such container" not in str(error):
                raise
