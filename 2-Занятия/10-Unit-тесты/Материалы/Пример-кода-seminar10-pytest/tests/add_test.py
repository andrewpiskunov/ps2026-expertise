from main import add
import pytest

# def test_add_positive_numbers():
#     # Arrange
#     a = 3
#     b = 4
#     expected = 8

#     # Act
#     result = add(a, b)

#     # Assert
#     assert result == expected

# def test_negative_numbers():
#     # Arrange
#     a = -3
#     b = -14

#     # Act
#     result = add(a, b)

#     # Assert
#     assert result == -17


@pytest.mark.parametrize(
    "a, b, c",
    [
        (1,2,3), 
        (-1,-2,-3),
        (1,-2,-1),
    ],
)
def test_params(a, b, c):
    assert add(a, b) == c
