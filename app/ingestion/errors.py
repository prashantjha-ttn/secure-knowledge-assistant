"""Errors raised while reading or storing documents."""


class IngestionError(Exception):
    """Raised when the manifest or document files cannot be ingested."""

    def __init__(self, messages: list[str]) -> None:
        self.messages = messages
        super().__init__("; ".join(messages))
