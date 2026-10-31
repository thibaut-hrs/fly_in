class ConfigError(Exception):
    """Raise when an input map does not respect the expected format."""

    def __init__(self,  message: str = "Unknown config error") -> None:
        """Create an error with a clear explanation for the user.

        Args:
            message (str): Value used as message.
        """
        super().__init__(message)
