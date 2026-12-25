"""What spec.md promises about the input."""
import re
from datetime import date


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    if not _keys(data, "events", "points", "best", "half_until", "min_starts"):
        yield "the input does not have exactly the five keys"
    points = data["points"]
    if not _list(points, 1, 30) or not all(_whole(value, 0, 1000) for value in points):
        yield "points is not 1 to 30 whole numbers from 0 to 1000"
    if any(after > before for before, after in zip(points, points[1:])):
        yield "a place earns more points than the one before it"
    if not _whole(data["best"], 1, 30):
        yield "best is not a whole number from 1 to 30"
    if not _whole(data["min_starts"], 0, 30):
        yield "min_starts is not a whole number from 0 to 30"
    if not _day(data["half_until"]):
        yield "half_until is not a day from 2000 to 2099"
    if not _list(data["events"], 0, 30):
        yield "events is not a list of at most 30"
    for event in data["events"]:
        if not _keys(event, "day", "results"):
            yield "an event does not have exactly the keys day and results"
        if not _day(event["day"]):
            yield "the day of an event is not a day from 2000 to 2099"
        if not _list(event["results"], 0, 30):
            yield "results is not a list of at most 30"
        yield from _result_problems(event["results"])
    days = [event["day"] for event in data["events"]]
    if len(set(days)) < len(days):
        yield "two events share a day"


def _result_problems(results):
    for result in results:
        if not _keys(result, "player", "place"):
            yield "a result does not have exactly the keys player and place"
        if type(result["player"]) is not str or not re.fullmatch("[a-z]{1,12}", result["player"]):
            yield "a player's name is not 1 to 12 letters a to z"
        if result["place"] is not None and type(result["place"]) is not int:
            yield "a place is neither a whole number nor null"
    if len({result["player"] for result in results}) < len(results):
        yield "a player is in an event twice"
    places = [result["place"] for result in results if result["place"] is not None]
    if any(place != 1 + sum(other < place for other in places) for place in places):
        yield "the places of an event don't follow from an order with ties"


def _keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _list(value, low, high):
    return type(value) is list and low <= len(value) <= high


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
