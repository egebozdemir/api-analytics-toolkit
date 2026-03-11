import logging


def get_log_level(level: str):
    """
    Maps a string log level to its corresponding logging module constant.

    @param level: The log level as a string ('INFO', 'DEBUG', 'ERROR').
    @return: The logging module constant for the specified level.
    """
    if level == 'INFO':
        return logging.INFO
    elif level == 'DEBUG':
        return logging.DEBUG
    elif level == 'ERROR':
        return logging.ERROR


def get_logger(level, formatter=None):
    """
    Configures and returns a logger with the specified level and formatter.

    @param level: The logging level (e.g., logging.INFO).
    @param formatter: The logging formatter. Defaults to a basic formatter.
    @:returns logger: logger instance
    """
    logger = logging.getLogger()
    logger.setLevel(level)

    if formatter is None:
        formatter = logging.Formatter('[%(asctime)s][%(levelname)s] %(message)s', datefmt='%Y-%m-%d %H:%M:%S')

    if logger.handlers:
        for handler in logger.handlers:
            handler.setFormatter(formatter)
    else:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    return logger
