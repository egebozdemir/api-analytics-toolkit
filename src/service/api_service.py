from src.config import API_BASE_URL, API_AUTH_HEADER_NAME, API_AUTH_KEY, ENDPOINTS_CONFIG
from src.service.request_service import RequestService


class ApiService:
    """
    A generic API service that reads URL pattern, headers, and params from config.
    """

    def __init__(self, api_request):
        self.api_request = api_request
        self.request_service = RequestService()
        self.api_base_url = API_BASE_URL
        self.api_auth_header = API_AUTH_HEADER_NAME
        self.api_auth_key = API_AUTH_KEY

        api_config = ENDPOINTS_CONFIG.get('api', {})
        self.url_pattern = api_config.get('url_pattern', '{base_url}/{entity}/{endpoint}')
        self.default_params = api_config.get('default_params', {})
        self.default_headers = api_config.get('default_headers', {})
        self.version_param_pattern = api_config.get('version_param_pattern', '{endpoint}Version')
        self.response_data_path = api_config.get('response_data_path', 'data')

    def send_request(self, additional_query_params: dict = None):
        """
        Sends an API request using configuration-driven URL, params, and headers.

        :param additional_query_params: Additional query parameters for the request.
        :return: Parsed JSON response data.
        """
        full_url = self.url_pattern.format(
            base_url=self.api_base_url,
            entity=self.api_request.entity,
            endpoint=self.api_request.endpoint
        )

        params = {}
        for key, pattern in self.default_params.items():
            params[key] = pattern.format(
                start_date=self.api_request.start_date,
                end_date=self.api_request.end_date,
                extra_params=self.api_request.extra_params
            )

        if additional_query_params:
            params.update(additional_query_params)

        headers = dict(self.default_headers)
        headers[self.api_auth_header] = self.api_auth_key

        response = self.request_service.fetch_request_with_retry(full_url, params, headers)

        if response is None:
            return None

        # Navigate to the response data path
        data = response
        if self.response_data_path:
            for key in self.response_data_path.split('.'):
                if isinstance(data, dict):
                    data = data.get(key)
                    if data is None:
                        return None
                else:
                    return None

        return data

    def get_version_query_params(self, version: str) -> dict:
        """Build version query parameter based on the endpoint."""
        param_name = self.version_param_pattern.format(endpoint=self.api_request.endpoint)
        return {param_name: version}
