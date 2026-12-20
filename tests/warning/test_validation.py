import pytest

from database.warning_db import MAX_WARNINGS, _check_amount
from exceptions.warning import (
    WarningAmountHighError,
    WarningAmountLowError,
)


@pytest.mark.parametrize("amount", [1, MAX_WARNINGS])
def test_check_amount_valid(amount: int) -> None:
    _check_amount(amount)


@pytest.mark.parametrize(
    "amount, expected_exception",
    [
        (0, WarningAmountLowError),
        (-1, WarningAmountLowError),
        (MAX_WARNINGS + 1, WarningAmountHighError),
    ],
)
def test_check_amount_invalid(
    amount: int, expected_exception: type[ValueError]
) -> None:
    with pytest.raises(expected_exception):
        _check_amount(amount)
