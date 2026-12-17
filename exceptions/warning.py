class WarningAmountLowError(ValueError):
    pass


class WarningAmountHighError(ValueError):
    pass


class WarningReasonLongError(ValueError):
    pass


class EmptyWarningReasonError(ValueError):
    pass


class WarningLimitExceededError(ValueError):
    pass


class WarningNotFoundError(ValueError):
    pass


class InsufficientWarningsError(ValueError):
    pass
