import logging
import os
import shutil

from src.service.storage.storage_backend import StorageBackend


class LocalStorage(StorageBackend):
    """Local file storage backend."""

    def __init__(self, base_path: str = './output'):
        self.base_path = base_path
        self._logger = logging.getLogger(__name__)

    def upload_file(self, path: str, filename: str, local_path: str) -> str:
        """
        Copies a file to the local storage directory.

        :param path: Destination subdirectory.
        :param filename: Name of the file at the destination.
        :param local_path: Path to the local file to copy.
        :return: Success message with the file location.
        """
        dest_dir = os.path.join(self.base_path, path)
        os.makedirs(dest_dir, exist_ok=True)

        dest_path = os.path.join(dest_dir, filename)
        shutil.copy2(local_path, dest_path)

        self._logger.info(f"File stored locally at {dest_path}")
        return f"File successfully stored at {dest_path}"
