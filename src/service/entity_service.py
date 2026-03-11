import logging

from src.config import (
    ENTITY_DISCOVERY_MODE, ENTITY_LIST, ENTITY_API_URL,
    ENTITY_API_HEADER_NAME, ENTITY_API_HEADER_VALUE,
    TEST_ENTITY_LIST, ENDPOINTS_CONFIG
)
from src.service.request_service import RequestService


class EntityService:
    """
    A generic entity discovery service.
    Supports static (env var) and API-based entity discovery.
    """

    def __init__(self):
        self.request_service = RequestService()
        self.mode = ENTITY_DISCOVERY_MODE

        entity_config = ENDPOINTS_CONFIG.get('entity_discovery', {})
        self.api_url = ENTITY_API_URL or entity_config.get('api_url', '')
        self.response_path = entity_config.get('response_path', 'partners')
        self.entity_name_field = entity_config.get('entity_name_field', 'name')

    def get_entity_list(self) -> list[str]:
        """
        Retrieves the list of entities based on the configured discovery mode.

        @return: list of entity names
        """
        if TEST_ENTITY_LIST:
            return TEST_ENTITY_LIST

        if self.mode == 'static':
            return self._get_static_entities()
        elif self.mode == 'api':
            return self._get_api_entities()
        else:
            raise ValueError(f"Unknown entity discovery mode: {self.mode}")

    def _get_static_entities(self) -> list[str]:
        """Read entities from the ENTITY_LIST environment variable."""
        if not ENTITY_LIST:
            logging.warning("ENTITY_LIST is empty. No entities configured.")
            return []
        return ENTITY_LIST

    def _get_api_entities(self) -> list[str]:
        """Discover entities by calling a configurable API endpoint."""
        try:
            headers = {}
            if ENTITY_API_HEADER_NAME and ENTITY_API_HEADER_VALUE:
                headers[ENTITY_API_HEADER_NAME] = ENTITY_API_HEADER_VALUE

            response = self.request_service.fetch_request_with_retry(self.api_url, {}, headers)
            if not response:
                logging.debug("No entity data received from API.")
                return []

            # Navigate to the entity list in the response
            data = response
            if self.response_path:
                for key in self.response_path.split('.'):
                    if isinstance(data, dict):
                        data = data.get(key, [])
                    else:
                        return []

            if not isinstance(data, list):
                logging.warning(f"Expected list at response path '{self.response_path}', got {type(data)}")
                return []

            return [item[self.entity_name_field] for item in data if self.entity_name_field in item]

        except Exception as e:
            logging.error(f"Error occurred while retrieving entity list: {e}")
            return []
