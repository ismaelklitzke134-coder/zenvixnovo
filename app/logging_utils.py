"""Helpers for diagnostic logging without exposing configuration secrets."""

import copy
import logging
import os
import re
import traceback


class SensitiveLogFilter(logging.Filter):
    """Sanitize application log records, including automatic Flask errors."""

    def filter(self, record):
        message = record.getMessage()
        if record.exc_info:
            record.exc_info = _sanitized_exc_info(record.exc_info)
        record.msg = redact_sensitive_text(message)
        record.args = ()
        return True


def install_sensitive_log_filter(logger) -> None:
    """Install one redacting filter on the application logger."""

    if not any(isinstance(item, SensitiveLogFilter) for item in logger.filters):
        logger.addFilter(SensitiveLogFilter())


def _sanitized_exception(error, seen=None):
    """Copy an exception while retaining its type and sanitized chain."""

    seen = set() if seen is None else seen
    if id(error) in seen:
        return None
    seen.add(id(error))

    sanitized = copy.copy(error)
    sanitized.args = tuple(
        redact_sensitive_text(argument) if isinstance(argument, str) else argument
        for argument in error.args
    )
    sanitized.__cause__ = (
        _sanitized_exception(error.__cause__, seen) if error.__cause__ else None
    )
    sanitized.__context__ = (
        _sanitized_exception(error.__context__, seen) if error.__context__ else None
    )
    sanitized.__suppress_context__ = error.__suppress_context__
    return sanitized


def _sanitized_exc_info(exc_info):
    exception_type, error, traceback_object = exc_info
    return exception_type, _sanitized_exception(error), traceback_object


POSTGRES_CREDENTIALS = re.compile(
    r"(?P<scheme>postgres(?:ql)?(?:\+\w+)?://)(?P<credentials>[^/\s@]+)@",
    re.IGNORECASE,
)
SENSITIVE_ASSIGNMENTS = re.compile(
    r"(?i)(\b(?:secret[_-]?key|password|token|authorization)\b\s*[=:]\s*)([^\s,;]+)"
)


def redact_sensitive_text(text: str) -> str:
    """Redact known environment secrets and common credential patterns."""

    redacted = text
    for variable_name in ("SECRET_KEY", "DATABASE_URL", "TEST_DATABASE_URL"):
        value = os.getenv(variable_name)
        if value:
            redacted = redacted.replace(value, "[REDACTED]")

    redacted = POSTGRES_CREDENTIALS.sub(r"\g<scheme>[REDACTED]@", redacted)
    return SENSITIVE_ASSIGNMENTS.sub(r"\1[REDACTED]", redacted)


def format_exception_without_secrets(error: BaseException) -> str:
    """Format an exception and traceback while redacting sensitive values."""

    traceback_text = "".join(
        traceback.format_exception(type(error), error, error.__traceback__)
    )
    return redact_sensitive_text("Erro interno do servidor\n" + traceback_text)
