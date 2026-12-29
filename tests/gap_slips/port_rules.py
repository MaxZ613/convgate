"""Made-up slips for the gap of port_rules: each is the first reference with a few lines changed."""
from pathlib import Path

SOURCE = (Path(__file__).parents[2] / "tasks" / "port_rules" / "check.py").read_text(encoding="utf-8")
COUNT = '        ranges[-1]["rule"][decider] += size\n'


def _slip(name, count, *more):
    source = SOURCE
    for old, new in [(COUNT, count), *more]:
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    space = {}
    exec(source, space)
    solve = space["reference"]
    solve.__name__ = name
    return solve


# The longest stretch without another rule in between wins.
longest_stretch = _slip("longest_stretch", '''        row = ranges[-1]
        same = joined and row["last"] == decider and gap == 0
        row["stretch"] = row["stretch"] + size if same else size
        row["last"] = decider
        row["rule"][decider] = max(row["rule"][decider], row["stretch"])
''', ('    for row in ranges:\n', '    for row in ranges:\n        del row["last"], row["stretch"]\n'))
# Every block between two boundaries of rules counts for itself.
longest_block = _slip("longest_block", '        ranges[-1]["rule"][decider] = max(ranges[-1]["rule"][decider], size)\n')
# A later piece of a rule overwrites the count of the earlier ones.
last_piece_only = _slip("last_piece_only", '        ranges[-1]["rule"][decider] = size\n')

SLIPS = {"separate_pieces": [longest_stretch, longest_block, last_piece_only]}
