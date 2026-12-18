import pysprof


def test_import() -> None:
    assert isinstance(pysprof.__version__, str)
