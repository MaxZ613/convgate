"""What spec.md promises about the input."""
import re
from datetime import date

PART = "(0|[1-9][0-9]{0,2})"
VERSION = re.compile(rf"({PART}(\.{PART}){{0,3}})(-(preview|beta|rc|fix)([1-9][0-9]?)?)?")


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    if not _keys(data, "releases", "limits", "current", "today", "wait"):
        yield "the input does not have exactly the five keys"
    if not _whole(data["wait"], 0, 365):
        yield "wait is not a whole number from 0 to 365"
    if not _day(data["today"]):
        yield "today is not a day from 2000 to 2099"
    if data["current"] is not None and not _version(data["current"]):
        yield "current is neither a version nor null"
    if type(data["limits"]) is not list or len(data["limits"]) > 10:
        yield "limits is not a list of at most 10"
    for limit in data["limits"]:
        if not _keys(limit, "kind", "version"):
            yield "a limit does not have exactly the keys kind and version"
        if type(limit["kind"]) is not str or limit["kind"] not in ("from", "below", "upto", "not"):
            yield "the kind of a limit is not one of the four"
        if not _version(limit["version"]):
            yield "a limit does not have a version"
        if limit["kind"] == "upto" and "-" in limit["version"]:
            yield "an upto limit has a stage"
    if type(data["releases"]) is not list or len(data["releases"]) > 100:
        yield "releases is not a list of at most 100"
    seen = set()
    for release in data["releases"]:
        if not _keys(release, "version", "build", "released", "withdrawn"):
            yield "a release does not have exactly the four keys"
        if not _version(release["version"]):
            yield "a release does not have a version"
        if not _whole(release["build"], 1, 10_000):
            yield "a build is not a whole number from 1 to 10000"
        if not _day(release["released"]):
            yield "released is not a day from 2000 to 2099"
        if release["released"] > data["today"]:
            yield "a release came out after today"
        if type(release["withdrawn"]) is not bool:
            yield "withdrawn is neither true nor false"
        same = _meaning(release["version"]), release["build"]
        if same in seen:
            yield "two releases with equal versions have the same build"
        seen.add(same)


def _version(text):
    return type(text) is str and VERSION.fullmatch(text) is not None


def _meaning(text):
    """The same value for versions that are equal, however they are written."""
    match = VERSION.fullmatch(text)
    parts = [int(part) for part in match[1].split(".")]
    stage = match.group(6)
    return *parts, *[0] * (4 - len(parts)), stage, int(match.group(7) or 1)


def _keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _whole(value, low, high):
    return type(value) is int and low <= value <= high


def _day(text):
    if type(text) is not str or not re.fullmatch("20[0-9]{2}-[0-9]{2}-[0-9]{2}", text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True
