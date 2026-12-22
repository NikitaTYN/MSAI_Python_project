"""Expected errors. Their messages are shown to the user."""


class BlackjackError(Exception):
    """Base class for every expected error."""


class InvalidAction(BlackjackError):
    pass


class InvalidBet(BlackjackError):
    pass


class StorageError(BlackjackError):
    pass
