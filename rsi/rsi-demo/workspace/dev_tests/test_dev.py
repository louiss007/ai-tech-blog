from workspace.bugs import add, is_even, max_of, parse_int


def test_add():
    assert add(2, 3) == 5


def test_is_even():
    assert is_even(4)


def test_max_of():
    assert max_of([3, 9, 1]) == 9


def test_parse_int():
    assert parse_int("42") == 42
