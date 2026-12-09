"""Selective abstract interfaces for replaceable infrastructure components."""

from app.core.interfaces.email import EmailSender
from app.core.interfaces.storage import FileStorage

__all__ = ["EmailSender", "FileStorage"]
