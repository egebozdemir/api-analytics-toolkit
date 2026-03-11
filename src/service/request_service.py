import logging
import time
import requests
from requests import RequestException

import src.helper.util


class ServerError500(Exception):
    """Exception raised for HTTP 500 errors."""
    pass


class RequestService:
    """
    Helper service class for making HTTP requests with retry logic.
    """

    @staticmethod
    def fetch_request_with_retry(url: str, params: dict, headers: dict, max_retries: int = 3):
        """
        Makes an HTTP GET request with retry logic for transient errors.

        :param url: Full URL of the request.
        :param params: Query parameters.
        :param headers: Request headers.
        :param max_retries: Maximum number of retry attempts.
        :return: Parsed JSON response.
        :raises: Exception if all retries fail or the response is invalid.
        """
        attempt = 0
        while attempt < max_retries:
            try:
                response = requests.get(url, headers=headers, params=params)

                if response.status_code == 200:
                    if src.helper.util.is_json(response):
                        return response.json()
                    else:
                        raise ValueError("Response is not valid JSON")

                elif response.status_code == 500:
                    raise ServerError500(f"Server error ({response.status_code}). No retries will be attempted.")

                elif response.status_code == 404:
                    logging.warning(f"Entity not found ({response.status_code}) at URL: {url} with params: {params}")
                    return None

                else:
                    raise ValueError(f"Unexpected response code: {response.status_code}")

            except (RequestException, ValueError) as e:
                if isinstance(e, ServerError500):
                    raise

                attempt += 1
                if attempt < max_retries:
                    wait_time = 2 ** attempt
                    logging.info(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    logging.info(f"Max retries reached: {max_retries}")
                    raise
