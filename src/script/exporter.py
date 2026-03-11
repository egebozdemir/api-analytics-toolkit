from src.model.config.export_script_config import ExportScriptConfig
from src.script.base_script import BaseScript
from src.service.entity_service import EntityService
from src.service.request_service import ServerError500
from src.service.storage.storage_factory import StorageFactory
import logging
import time
from src.config import DEFAULT_EXTRA_PARAMS
from src.helper import date_helper, util
from src.service.mapper import response_mapper
from src.model.api_request import ApiRequest
from src.service.api_service import ApiService
from src.service.io_service import IOService


class Exporter(BaseScript):
    def __init__(self, config: ExportScriptConfig):
        self.script_name = util.camel_case_to_kebab_case(Exporter.__name__)
        self.entities = EntityService().get_entity_list()
        self.storage = StorageFactory.get_backend()
        self.io_service = IOService()
        self.config = config

    def handler(self):
        date = start_date = end_date = self.config.date
        extra_params = self.config.extra_params or DEFAULT_EXTRA_PARAMS
        script_start_time = time.time()

        logging.info(
            f"Starting data fetch for {self.script_name} on {len(self.entities)} entities. "
        )

        for index, entity in enumerate(self.entities):
            entity_start_time = time.time()
            logging.info(f"{index + 1}/{len(self.entities)} {entity} started.")

            for metric_name in response_mapper.get_all_metric_names():
                try:
                    endpoint_start_time = time.time()

                    definition = response_mapper.get_metric_definition(metric_name)
                    storage_path = f"exporter/{metric_name}/date={date}"

                    response_start_time = time.time()
                    api_service = ApiService(ApiRequest(
                        entity=entity,
                        endpoint=definition.endpoint,
                        start_date=date_helper.convert_to_slash_date(start_date),
                        end_date=date_helper.convert_to_slash_date(end_date),
                        extra_params=extra_params
                    ))
                    response = api_service.send_request()
                    response_time = time.time() - response_start_time

                    if response is None:
                        logging.warning(
                            f"No response received (404) for '{metric_name}' metric of '{entity}'. Skipping.")
                        continue

                    metrics = response_mapper.collect_metrics(metric_name, response, entity)
                    data = util.obj_list_to_dict_list(metrics)

                    if not data:
                        logging.info(f"No data for '{metric_name}' metric of '{entity}', skipping CSV creation.")
                        continue

                    csv_file_name = f'{metric_name}-{entity}-{self.config.date}.csv'
                    csv_file_location = util.get_output_file_location(csv_file_name)
                    self.io_service.create_csv_file_header(csv_file_location, data=definition.get_field_names())
                    self.io_service.write_data_to_csv(csv_file_location, data=data)

                    upload_start_time = time.time()
                    self.storage.upload_file(storage_path, csv_file_name, csv_file_location)
                    upload_time = time.time() - upload_start_time

                    endpoint_time = time.time() - endpoint_start_time
                    logging.info(
                        f"Total time for the '{metric_name}' metric of '{entity}': {endpoint_time:.2f} seconds. "
                        f"Endpoint response time is {response_time:.2f} seconds. "
                        f"Upload time is {upload_time:.2f} seconds.")

                except ServerError500 as err:
                    logging.error(f"Error processing {entity}: {err}")
                    break

                except ValueError as err:
                    logging.error(f"Error processing {entity}: {err}")

                time.sleep(self.config.sleep_between_requests)

            entity_time = time.time() - entity_start_time
            logging.info(f"Total processing time for entity '{entity}': {entity_time:.2f} seconds.")
            logging.info(f"{index + 1}/{len(self.entities)} {entity} completed.")

        total_time = time.time() - script_start_time
        logging.info(f"Total script runtime: {total_time:.2f} seconds.")
