"""Exceptions shared by services and the user interface."""
class ZoteroError(Exception):
    """Base exception for expected application errors."""


class ValidationError(ZoteroError):
    pass


class DuplicateReferenceError(ZoteroError):
    pass


class ReferenceNotFoundError(ZoteroError):
    pass


class DatabaseError(ZoteroError):
    pass


class AttachmentError(ZoteroError):
    pass


class APIError(ZoteroError):
    pass
