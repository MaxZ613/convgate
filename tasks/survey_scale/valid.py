"""What spec.md promises about the input."""
import re


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    if not _keys(data, "lowest", "highest", "items", "sheets", "max_missing", "flat_from", "cuts"):
        yield "the input does not have exactly the seven keys"
    if not _whole(data["lowest"], 0, 9):
        yield "lowest is not a whole number from 0 to 9"
    if not _whole(data["highest"], data["lowest"] + 1, 10):
        yield "highest is not a whole number from lowest + 1 to 10"
    if not _whole(data["max_missing"], 0, 40):
        yield "max_missing is not a whole number from 0 to 40"
    if not _whole(data["flat_from"], 1, 40):
        yield "flat_from is not a whole number from 1 to 40"
    cuts = data["cuts"]
    if not _list(cuts, 0, 10) or not all(_whole(cut, 0, 400) for cut in cuts):
        yield "cuts is not a list of at most 10 whole numbers from 0 to 400"
    if any(after <= before for before, after in zip(cuts, cuts[1:])):
        yield "the cuts are not all different, lowest first"
    if not _list(data["items"], 1, 40):
        yield "items is not a list of 1 to 40"
    for item in data["items"]:
        if not _keys(item, "scale", "reversed"):
            yield "an item does not have exactly the keys scale and reversed"
        if not _name(item["scale"]):
            yield "the name of a scale is not 1 to 12 letters a to z"
        if type(item["reversed"]) is not bool:
            yield "reversed is neither true nor false"
    if not _list(data["sheets"], 0, 100):
        yield "sheets is not a list of at most 100"
    for sheet in data["sheets"]:
        if not _keys(sheet, "person", "answers"):
            yield "a sheet does not have exactly the keys person and answers"
        if not _name(sheet["person"]):
            yield "the name of a person is not 1 to 12 letters a to z"
        if type(sheet["answers"]) is not list or len(sheet["answers"]) != len(data["items"]):
            yield "a sheet does not have one answer per item"
        if not all(answer is None or _whole(answer, 0, 99) for answer in sheet["answers"]):
            yield "an answer is neither a whole number from 0 to 99 nor null"


def _keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _list(value, low, high):
    return type(value) is list and low <= len(value) <= high


def _whole(value, low, high):
    return type(value) is int and low <= value <= high


def _name(text):
    return type(text) is str and re.fullmatch("[a-z]{1,12}", text) is not None
