"""A version class with its own comparison, one small class method per limit, and groups of equal versions."""

from datetime import datetime, timedelta
from functools import total_ordering
from itertools import groupby, zip_longest

UNFINISHED = ("preview", "beta", "rc")


@total_ordering
class Version:
    def __init__(self, text):
        number, _, stage = text.partition("-")
        self.parts = [int(part) for part in number.split(".")]
        self.stage = stage.rstrip("0123456789")
        self.counter = int(stage[len(self.stage) :] or "1")

    @property
    def line(self):
        return self.parts[0]

    @property
    def unfinished(self):
        return self.stage in UNFINISHED

    def compare_numbers(self, other):
        for mine, theirs in zip_longest(self.parts, other.parts, fillvalue=0):
            if mine != theirs:
                return -1 if mine < theirs else 1
        return 0

    def same_number(self, other):
        return self.compare_numbers(other) == 0

    def suffix(self):
        return ("preview", "beta", "rc", "", "fix").index(self.stage), self.counter

    def __eq__(self, other):
        return self.same_number(other) and self.suffix() == other.suffix()

    def __lt__(self, other):
        order = self.compare_numbers(other)
        return order < 0 or (order == 0 and self.suffix() < other.suffix())

    __hash__ = None


class Limits:
    def __init__(self, limits):
        self.limits = [(getattr(self, "check_" + limit["kind"]), Version(limit["version"])) for limit in limits]
        self.early = [Version(l["version"]) for l in limits if l["kind"] == "from"]
        self.early = [version for version in self.early if version.unfinished]

    @staticmethod
    def check_from(version, limit):
        return not version < limit

    @staticmethod
    def check_below(version, limit):
        if limit.stage == "" and version.unfinished and version.same_number(limit):
            return False
        return version < limit

    @staticmethod
    def check_upto(version, limit):
        width = len(limit.parts)
        cut = (version.parts + [0, 0, 0])[:width]
        return cut <= limit.parts

    @staticmethod
    def check_not(version, limit):
        return not version == limit

    def allow(self, version):
        return all(check(version, limit) for check, limit in self.limits)

    def allow_unfinished(self, version):
        return any(version.same_number(early) for early in self.early)


def solve(data):
    limits = Limits(data["limits"])
    current = None if data["current"] is None else Version(data["current"])
    today = datetime.strptime(data["today"], "%Y-%m-%d")
    waited = today - timedelta(days=data["wait"])

    def on_offer(version, release):
        if version.unfinished and not limits.allow_unfinished(version):
            return False
        if release["withdrawn"] and (current is None or version != current):
            return False
        if version.stage != "fix" and not datetime.strptime(release["released"], "%Y-%m-%d") < waited:
            return False
        return limits.allow(version)

    releases = [(Version(release["version"]), release) for release in data["releases"]]
    releases = [pair for pair in releases if on_offer(*pair)]
    releases.sort(key=lambda pair: pair[0], reverse=True)

    offered = []
    pick = pick_line = None
    for version, group in groupby(releases, key=lambda pair: pair[0]):
        group = sorted((release for _, release in group), key=lambda release: release["build"])
        entries = [{"version": release["version"], "build": release["build"]} for release in group]
        offered += entries
        if current is None:
            if pick is None:
                pick = entries[-1]
        elif version >= current and version.line != pick_line:
            # The highest version of a line comes first, and the lowest line comes last.
            pick, pick_line = entries[-1], version.line
    return {"offered": offered, "pick": dict(pick) if pick else None}
