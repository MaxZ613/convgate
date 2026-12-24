import pytest

pytest_plugins = ["tools.record_test_runs"]


@pytest.fixture(autouse=True)
def children_do_not_record(monkeypatch):
    """A pytest started by a test must not write to this repo's real record."""
    monkeypatch.setenv("MC_TEST_RECORD", "0")
