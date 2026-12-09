from main import divide
import pytest

def test_divide_positive_numbers():
    # Arrange
    a = 10
    b = 2

    # Act
    result = divide(a, b)

    # Assert
    assert result == 5

def test_divide_by_zero():
    # Arrange
    a = 10
    b = 0

    # Act & Assert
    with pytest.raises(ZeroDivisionError):
        divide(a, b)
