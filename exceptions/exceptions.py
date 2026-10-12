class ConfigError(Exception):
    def __init__(self,  message: str = "Unknown config error") -> None:
        super().__init__(message)
