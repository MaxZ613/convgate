import pytest

np = pytest.importorskip("numpy")
from convgate import how_many  # noqa: E402

GAPS = np.array([1.0, 0.8, 0.1, 0.0, 0.0, -0.1])


def rng():
    return np.random.default_rng(1)


def test_the_two_largest_get_rarer():
    assert np.allclose(how_many.odds(GAPS, 1.0), 1 / 6)
    assert np.allclose(how_many.odds(GAPS, 0.0), [0, 0, .25, .25, .25, .25])
    assert np.isclose(how_many.odds(-GAPS, 0.5)[0] * 2, how_many.odds(-GAPS, 0.5)[2])


def test_a_clear_difference_is_settled_and_none_is_not():
    assert all(how_many.verdicts(np.full(20, 0.3), rng()))
    assert not any(how_many.verdicts(np.zeros(20), rng()))
    assert not any(how_many.verdicts(np.full(20, -0.3), rng()))


def test_more_tasks_help_and_false_alarms_stay_rare():
    few, many = (how_many.settled(GAPS, n, 1.0, rng(), runs=200)[1] for n in (8, 60))
    assert many > few and many > 0.9
    assert how_many.settled(GAPS, 60, 1.0, rng(), runs=300, no_effect=True)[1] < 0.07


def test_old_tasks_are_added():
    assert how_many.settled(np.zeros(6), 6, 1.0, rng(), known=np.full(60, 0.5), runs=20)[1] == 1
