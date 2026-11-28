from workspace.bugs import add, is_even, max_of, normalize, parse_int


def test_add_positive():
    assert add(2, 3) == 5


def test_add_negative():
    assert add(-2, -3) == -5


def test_is_even_true():
    assert is_even(4)


def test_is_even_false():
    assert not is_even(3)


def test_max_of_mixed():
    assert max_of([3, 9, 1]) == 9


def test_max_of_negative():
    assert max_of([-5, -2, -9]) == -2


def test_normalize_spaces():
    assert normalize("  Hello ") == "hello"


def test_normalize_empty():
    assert normalize("") == ""


def test_parse_int_ok():
    assert parse_int("42") == 42


def test_parse_int_bad():
    assert parse_int("x") is None
