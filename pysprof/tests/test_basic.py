import pysprof


def test_import():
    assert isinstance(pysprof.__version__, str)
