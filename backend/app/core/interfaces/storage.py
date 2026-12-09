"""File storage abstraction for replaceable storage backends (Local disk, S3-compatible)."""

from abc import ABC, abstractmethod


class FileStorage(ABC):
    """Contract for saving, resolving, and deleting uploaded assets."""

    @abstractmethod
    async def save(
        self,
        *,
        content: bytes,
        destination_path: str,
        content_type: str,
    ) -> str:
        """Persist file bytes and return the stored relative path or public URL."""

    @abstractmethod
    async def delete(self, path_or_url: str) -> None:
        """Remove a previously stored file if it exists."""

    @abstractmethod
    def get_url(self, stored_path: str) -> str:
        """Resolve a stored path into a client-accessible URL."""
