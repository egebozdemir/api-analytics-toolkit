from abc import ABC, abstractmethod


class StorageBackend(ABC):
    """Abstract base class for storage backends."""

    @abstractmethod
    def upload_file(self, path: str, filename: str, local_path: str) -> str:
        """
        Upload a file to the storage backend.

        :param path: Destination path/prefix in the storage backend.
        :param filename: Name of the file at the destination.
        :param local_path: Path to the local file to upload.
        :return: Success message with the storage location.
        """
        pass
