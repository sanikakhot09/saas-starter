import asyncio
from pathlib import Path, PurePosixPath

from app.core.config import get_settings
from app.core.interfaces.storage import FileStorage


class LocalFileStorage(FileStorage):
    async def save(self, *, content: bytes, destination_path: str, content_type: str) -> str:
        relative = PurePosixPath(destination_path)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Invalid storage path")
        root = Path(get_settings().upload_dir).resolve()
        destination = (root / Path(*relative.parts)).resolve()
        if root not in destination.parents:
            raise ValueError("Invalid storage path")
        await asyncio.to_thread(destination.parent.mkdir, parents=True, exist_ok=True)
        await asyncio.to_thread(destination.write_bytes, content)
        return f"/uploads/{relative.as_posix()}"

    async def delete(self, path_or_url: str) -> None:
        prefix = "/uploads/"
        if not path_or_url.startswith(prefix):
            return
        path = Path(get_settings().upload_dir, path_or_url[len(prefix):]).resolve()
        root = Path(get_settings().upload_dir).resolve()
        if root in path.parents and path.is_file():
            await asyncio.to_thread(path.unlink)

    def get_url(self, stored_path: str) -> str:
        return stored_path
