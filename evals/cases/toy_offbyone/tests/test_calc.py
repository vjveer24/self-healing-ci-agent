from calc import average


def test_average_basic():
    assert average([2, 4, 6]) == 4


def test_average_single():
    assert average([5]) == 5


def test_average_zeros():
    assert average([0, 0, 0]) == 0