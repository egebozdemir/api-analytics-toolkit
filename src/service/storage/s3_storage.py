import time
import logging

from src.service.storage.storage_backend import StorageBackend


class S3Storage(StorageBackend):
    """AWS S3 storage backend."""

    def __init__(self, bucket: str, base_path: str, region: str):
        import boto3
        from botocore.exceptions import NoCredentialsError, BotoCoreError, ClientError

        self.s3_bucket_name = bucket
        self.s3_base_path = base_path
        self._s3_client = boto3.client('s3', region_name=region)
        self._logger = logging.getLogger(__name__)

    def upload_file(self, path: str, filename: str, local_path: str,
                    retry_attempts: int = 3, delay: float = 0.1) -> str:
        """
        Uploads a file to S3 with retry logic.

        :param path: Destination path in the S3 bucket (relative to the base path).
        :param filename: Name of the file at the destination.
        :param local_path: Path to the local file to upload.
        :param retry_attempts: Number of retries in case of failure.
        :param delay: Delay (in seconds) between retry attempts.
        :return: Success message with the S3 URL.
        """
        from botocore.exceptions import NoCredentialsError, BotoCoreError, ClientError

        full_s3_path = f"{self.s3_base_path}/{path}/{filename}".strip("/")
        for attempt in range(retry_attempts):
            try:
                self._s3_client.upload_file(local_path, self.s3_bucket_name, full_s3_path)
                self._logger.info(f"File uploaded successfully to s3://{self.s3_bucket_name}/{full_s3_path}")
                return f"File successfully uploaded to s3://{self.s3_bucket_name}/{full_s3_path}"
            except FileNotFoundError as e:
                self._logger.error(f"File not found: {local_path}")
                raise e
            except NoCredentialsError as e:
                self._logger.error("AWS credentials not available.")
                raise e
            except (ClientError, BotoCoreError) as e:
                self._logger.warning(f"Attempt {attempt + 1} failed: {e}")
                if attempt < retry_attempts - 1:
                    time.sleep(delay)
                else:
                    self._logger.error(f"All retry attempts failed. Could not upload {local_path} to S3.")
                    raise e
