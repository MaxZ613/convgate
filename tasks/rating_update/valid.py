"""What spec.md promises about the input."""
import re

SETTINGS = {"min_games": (1, 20), "pair_limit": (1, 20), "new_until": (0, 100), "top": (0, 4000),
            "grace": (0, 24), "decay": (0, 200), "floor": (0, 4000)}


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    if not _keys(data, "players", "periods", *SETTINGS):
        yield "the input does not have exactly the nine keys"
    for name, (low, high) in SETTINGS.items():
        if not _whole(data[name], low, high):
            yield f"{name} is not a whole number from {low} to {high}"
    if not _list(data["players"], 1, 40):
        yield "players is not a list of 1 to 40"
    for player in data["players"]:
        yield from _player_problems(player)
    names = [player["name"] for player in data["players"]]
    if len(set(names)) < len(names):
        yield "two players have the same name"
    if not _list(data["periods"], 0, 24):
        yield "periods is not a list of at most 24"
    for period in data["periods"]:
        if not _list(period, 0, 100):
            yield "a period is not a list of at most 100 games"
        for game in period:
            yield from _game_problems(game, names)


def _player_problems(player):
    if not _keys(player, "name", "rating", "peak", "games"):
        yield "a player does not have exactly the four keys"
    if type(player["name"]) is not str or not re.fullmatch("[a-z]{1,12}", player["name"]):
        yield "a name is not 1 to 12 letters a to z"
    if not _whole(player["games"], 0, 10_000):
        yield "games is not a whole number from 0 to 10,000"
    if player["rating"] is None:
        if player["peak"] is not None or player["games"] != 0:
            yield "a player without a rating has a peak or games"
        return
    if not _whole(player["rating"], 0, 4000) or not _whole(player["peak"], 0, 4000):
        yield "a rating or its peak is not a whole number from 0 to 4000"
    if player["peak"] < player["rating"]:
        yield "a peak is below the rating"


def _game_problems(game, names):
    if not _keys(game, "a", "b", "winner", "forfeit"):
        yield "a game does not have exactly the four keys"
    if not all(type(game[side]) is str and game[side] in names for side in "ab"):
        yield "a game has a player who is not in players"
    if game["a"] == game["b"]:
        yield "somebody plays against themselves"
    if game["winner"] is not None and (type(game["winner"]) is not str or game["winner"] not in (game["a"], game["b"])):
        yield "the winner did not play in the game"
    if type(game["forfeit"]) is not bool:
        yield "forfeit is neither true nor false"
    if game["forfeit"] and game["winner"] is None:
        yield "a forfeited game has no winner"


def _keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _list(value, low, high):
    return type(value) is list and low <= len(value) <= high


def _whole(value, low, high):
    return type(value) is int and low <= value <= high
