import re

import pytest

from database.warndb import MAX_WARNINGS, _check_amount


@pytest.mark.parametrize("amount", [1, MAX_WARNINGS])
def test_check_amount_valid(amount: int) -> None:
    _check_amount(amount)


@pytest.mark.parametrize(
    "amount, expected_message",
    [
        (0, "amount는 1 이상"),
        (-1, "amount는 1 이상"),
        (MAX_WARNINGS + 1, f"amount는 {MAX_WARNINGS} 이하"),
    ],
)
def test_check_amount_invalid(amount: int, expected_message: str) -> None:
    with pytest.raises(ValueError, match=re.escape(expected_message)):
        _check_amount(amount)
