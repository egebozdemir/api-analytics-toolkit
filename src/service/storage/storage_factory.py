from src.config import STORAGE_BACKEND, S3_BUCKET, S3_BASE_PATH, AWS_REGION, ENDPOINTS_CONFIG
from src.service.storage.storage_backend import StorageBackend
from src.service.storage.local_storage import LocalStorage


class StorageFactory:
    """Factory to select the appropriate storage backend from config."""

    @staticmethod
    def get_backend() -> StorageBackend:
        """
        Returns the appropriate storage backend based on the STORAGE_BACKEND config.

        :return: A StorageBackend instance.
        """
        storage_config = ENDPOINTS_CONFIG.get('storage', {})
        backend = STORAGE_BACKEND

        if backend == 'local':
            base_path = storage_config.get('local_base_path', './output')
            return LocalStorage(base_path=base_path)

        elif backend == 's3':
            from src.service.storage.s3_storage import S3Storage
            bucket = S3_BUCKET or storage_config.get('s3_bucket', '')
            base_path = S3_BASE_PATH or storage_config.get('s3_base_path', 'analytics')
            region = AWS_REGION or storage_config.get('s3_region', 'us-east-1')

            if not bucket:
                raise ValueError("S3_BUCKET must be set when using S3 storage backend.")

            return S3Storage(bucket=bucket, base_path=base_path, region=region)

        else:
            raise ValueError(
                f"Unknown storage backend: '{backend}'. Supported backends: local, s3"
            )
