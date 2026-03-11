import logging
import time
import random

from src.config import DEFAULT_EXTRA_PARAMS
from src.helper import util, date_helper
from src.model.api_request import ApiRequest
from src.model.config.loader_script_config import LoaderScriptConfig
from src.script.base_script import BaseScript
from src.service.api_service import ApiService
from src.service.entity_service import EntityService
from src.service.mapper import response_mapper
from src.service.request_service import ServerError500


class Loader(BaseScript):
    def __init__(self, config: LoaderScriptConfig):
        self.script_name = util.camel_case_to_kebab_case(Loader.__name__)
        self.entities = self._get_entity_list(config)
        self.config = config

        self.total_sent = 0
        self.total_successful = 0
        self.total_errors = 0
        self.response_times = []

    def handler(self):
        """Main handler for the loader script."""
        logging.info(
            f"Starting load test with {self.script_name}. "
            f"Total requests: {self.config.total_requests}, "
            f"Sleep between requests: {self.config.sleep_between_requests}s, "
            f"Entities: {len(self.entities)}, "
            f"Metrics: {self.config.metrics}"
        )

        start_time = time.time()

        try:
            for request_num in range(1, self.config.total_requests + 1):
                self._send_single_request(request_num)

                if request_num < self.config.total_requests:
                    time.sleep(self.config.sleep_between_requests)

        except KeyboardInterrupt:
            logging.info("Load test interrupted by user")

        total_time = time.time() - start_time
        self._log_final_statistics(total_time)

    def _send_single_request(self, request_num: int):
        """Send a single API request with random entity and metric selection."""
        try:
            entity = random.choice(self.entities)
            metric_name = random.choice(self.config.metrics)
            extra_params = self.config.extra_params or DEFAULT_EXTRA_PARAMS

            definition = response_mapper.get_metric_definition(metric_name)

            apr = ApiRequest(
                entity=entity,
                endpoint=definition.endpoint,
                start_date=date_helper.convert_to_slash_date(self.config.start_date),
                end_date=date_helper.convert_to_slash_date(self.config.end_date),
                extra_params=extra_params
            )

            api_service = ApiService(apr)
            query_params = api_service.get_version_query_params(self.config.version)

            request_start_time = time.time()
            response = api_service.send_request(query_params)
            request_time = time.time() - request_start_time

            self.total_sent += 1

            if response is not None:
                self.total_successful += 1
                if self.config.log_response_times:
                    self.response_times.append(request_time)

                if request_num % 10 == 0 or request_num <= 5:
                    logging.info(
                        f"Request {request_num}/{self.config.total_requests} - "
                        f"Entity: {entity}, Metric: {metric_name}, "
                        f"Response time: {request_time:.3f}s"
                    )
            else:
                if not self.config.ignore_errors:
                    logging.warning(f"Request {request_num} failed - Entity: {entity}, Metric: {metric_name}")
                self.total_errors += 1

        except (ServerError500, ValueError, Exception) as e:
            self.total_errors += 1
            self.total_sent += 1

            if not self.config.ignore_errors:
                logging.error(f"Request {request_num} error: {e}")
            elif self.total_errors <= 5:
                logging.warning(f"Request {request_num} error (ignored): {e}")

    def _get_entity_list(self, config: LoaderScriptConfig) -> list[str]:
        """Get entity list based on config - either specified entities or all entities."""
        if config.entities:
            logging.info(f"Using specified entities: {config.entities}")
            return config.entities
        else:
            all_entities = EntityService().get_entity_list()
            logging.info(f"Using all available entities ({len(all_entities)} total)")
            return all_entities

    def _log_final_statistics(self, total_time: float):
        """Log comprehensive statistics about the load test."""
        success_rate = (self.total_successful / self.total_sent * 100) if self.total_sent > 0 else 0
        error_rate = (self.total_errors / self.total_sent * 100) if self.total_sent > 0 else 0
        avg_rps = self.total_sent / total_time if total_time > 0 else 0

        logging.info("=" * 60)
        logging.info("LOAD TEST COMPLETED - FINAL STATISTICS")
        logging.info("=" * 60)
        logging.info(f"Total execution time: {total_time:.2f} seconds")
        logging.info(f"Total requests sent: {self.total_sent}")
        logging.info(f"Successful requests: {self.total_successful}")
        logging.info(f"Failed requests: {self.total_errors}")
        logging.info(f"Success rate: {success_rate:.1f}%")
        logging.info(f"Error rate: {error_rate:.1f}%")
        logging.info(f"Average RPS: {avg_rps:.2f}")

        if self.response_times and self.config.log_response_times:
            avg_response_time = sum(self.response_times) / len(self.response_times)
            min_response_time = min(self.response_times)
            max_response_time = max(self.response_times)

            logging.info(f"Average response time: {avg_response_time:.3f}s")
            logging.info(f"Min response time: {min_response_time:.3f}s")
            logging.info(f"Max response time: {max_response_time:.3f}s")

        logging.info("=" * 60)
