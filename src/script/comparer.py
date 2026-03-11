import logging
import time
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from dataclasses import dataclass, asdict

from src.enum.compare_aggregation import CompareAggregation
from src.script.base_script import BaseScript
from src.model.config.compare_script_config import CompareScriptConfig, CompareScriptConfigFields
from src.service.entity_service import EntityService
from src.config import DEFAULT_EXTRA_PARAMS
from src.helper import date_helper, util
from src.service.mapper import response_mapper
from src.model.api_request import ApiRequest
from src.service.api_service import ApiService
from src.service.io_service import IOService
from src.service.request_service import ServerError500
from src.service.storage.storage_factory import StorageFactory


@dataclass
class HeadFields:
    metric: str
    comparison_type: str
    aggregation: str
    first_start_date: str
    first_end_date: str
    second_start_date: str
    second_end_date: str
    first_month: str
    second_month: str


class Comparer(BaseScript):
    def __init__(self, config: CompareScriptConfig):
        self.script_name = util.camel_case_to_kebab_case(Comparer.__name__)
        self.entities = EntityService().get_entity_list()
        self.storage = StorageFactory.get_backend()
        self.io_service = IOService()

        self.config = config
        self.compare_type = config.comparison_type
        self.csv_file_name = self.get_csv_file_name(self.script_name)
        self.csv_file_location = util.get_output_file_location(self.csv_file_name)

    def handler(self):
        logging.info(
            f"Starting data fetch for {self.script_name} on {len(self.entities)} entities. "
            f"Comparison Type: {self.compare_type.value}, Output File: {self.csv_file_location}"
        )

        self.io_service.create_csv_file_header(self.csv_file_location, data=self.get_csv_head_columns())

        for index, entity in enumerate(self.entities):
            logging.info(f"{index + 1}/{len(self.entities)} {entity} started.")

            try:
                self.process_experiments(entity)
                time.sleep(self.config.sleep_between_requests)

            except (ServerError500, ValueError) as err:
                logging.error(f"Error processing {entity}: {err}")

            logging.info(f"{index + 1}/{len(self.entities)} {entity} completed.")

        storage_path = f"comparer/{self.config.comparison_type.value}/{date_helper.get_current_calendar_date()}"
        self.storage.upload_file(storage_path, self.csv_file_name, self.csv_file_location)

    def process_experiments(self, entity: str):
        """Processes both first and second experiments dynamically."""
        first_start, first_end, first_aggregation = self.get_experiment_dates(self.config.first)
        second_start, second_end, second_aggregation = self.get_experiment_dates(self.config.second)

        if first_aggregation == second_aggregation == CompareAggregation.DATE_RANGE:
            self.fetch_and_compare(entity, first_start, first_end, second_start, second_end)
            return

        current_date_first = first_start
        current_date_second = second_start

        while current_date_first <= first_end and current_date_second <= second_end:
            first_aggregation_dates = self.get_aggregation_dates(current_date_first, first_aggregation)
            second_aggregation_dates = self.get_aggregation_dates(current_date_second, second_aggregation)

            self.fetch_and_compare(
                entity,
                first_aggregation_dates[0], first_aggregation_dates[1],
                second_aggregation_dates[0], second_aggregation_dates[1]
            )

            current_date_first = self.update_current_date(current_date_first, first_aggregation)
            current_date_second = self.update_current_date(current_date_second, second_aggregation)

    def get_experiment_dates(self, experiment_config: CompareScriptConfigFields):
        """Extracts and parses start_date, end_date, and aggregation for each experiment separately."""
        start_date = datetime.strptime(experiment_config.start_date, "%Y-%m-%d")
        end_date = datetime.strptime(experiment_config.end_date, "%Y-%m-%d")
        return start_date, end_date, experiment_config.aggregation

    def fetch_and_compare(self, entity: str, first_start: datetime, first_end: datetime, second_start: datetime,
                          second_end: datetime):
        """Fetches and compares data for the given date ranges."""
        first_start_date_str, first_end_date_str = map(date_helper.convert_date_to_ymd, (first_start, first_end))
        second_start_date_str, second_end_date_str = map(date_helper.convert_date_to_ymd, (second_start, second_end))

        logging.info(f"Fetching first experiment data: {first_start_date_str} - {first_end_date_str}")
        first_exp_response = self.fetch_experiment_data(entity, self.config.first, first_start_date_str,
                                                        first_end_date_str)

        logging.info(f"Fetching second experiment data: {second_start_date_str} - {second_end_date_str}")
        second_exp_response = self.fetch_experiment_data(entity, self.config.second, second_start_date_str,
                                                         second_end_date_str)

        head_fields = HeadFields(comparison_type=self.config.comparison_type.value,
                                 metric=self.config.first.metric,
                                 aggregation=self.config.first.aggregation.value,
                                 first_start_date=first_start_date_str,
                                 first_end_date=first_end_date_str,
                                 second_start_date=second_start_date_str,
                                 second_end_date=second_end_date_str,
                                 first_month=date_helper.convert_ymd_to_ym(first_start_date_str),
                                 second_month=date_helper.convert_ymd_to_ym(second_start_date_str))

        self.write_experiment_data(entity, head_fields, first_exp_response, second_exp_response)

    def fetch_experiment_data(self, entity: str, experiment_config: CompareScriptConfigFields, start_date_str: str,
                              end_date_str: str):
        """Fetches data dynamically based on the experiment config."""
        metric_name = experiment_config.metric
        definition = response_mapper.get_metric_definition(metric_name)
        extra_params = experiment_config.extra_params or DEFAULT_EXTRA_PARAMS

        api_service = ApiService(ApiRequest(
            entity=entity,
            endpoint=definition.endpoint,
            start_date=date_helper.convert_to_slash_date(start_date_str),
            end_date=date_helper.convert_to_slash_date(end_date_str),
            extra_params=extra_params
        ))

        query_params = api_service.get_version_query_params(experiment_config.version)
        return api_service.send_request(query_params)

    def write_experiment_data(self, entity: str, head_fields: HeadFields, first_exp_response: dict,
                              second_exp_response: dict):
        """Writes experiment data into CSV immediately after processing an aggregation."""
        metric_name = self.config.first.metric

        first_exp_metrics = response_mapper.collect_metrics(metric_name, first_exp_response, entity)
        second_exp_metrics = response_mapper.collect_metrics(metric_name, second_exp_response, entity)

        definition = response_mapper.get_metric_definition(metric_name)
        merge_identifier = definition.get_identifier()

        merged_data = util.merge_dataclasses_to_json_with_prefix_interleaved_order(first_exp_metrics,
                                                                                   second_exp_metrics,
                                                                                   merge_identifier,
                                                                                   "first_",
                                                                                   "second_")
        final_data = util.merge_head_fields(head_fields=asdict(head_fields), data=merged_data)

        if len(final_data) == 0:
            logging.info(f"Skipping. No data found for {entity}.")

        self.io_service.write_data_to_csv(self.csv_file_location, data=final_data)

    def get_aggregation_dates(self, current_date: datetime, aggregation: CompareAggregation):
        """Returns start and end dates for a given aggregation."""
        if aggregation == CompareAggregation.DAILY:
            return current_date, current_date
        elif aggregation == CompareAggregation.MONTHLY:
            start_aggregation_date = current_date.replace(day=1)
            last_day_of_month = (start_aggregation_date + relativedelta(months=1, days=-1)).day
            return start_aggregation_date, start_aggregation_date.replace(day=last_day_of_month)
        return None, None

    def update_current_date(self, current_date: datetime, aggregation: CompareAggregation):
        """Moves to the next date range for iteration."""
        if aggregation == CompareAggregation.DAILY:
            return current_date + timedelta(days=1)
        elif aggregation == CompareAggregation.MONTHLY:
            return current_date + relativedelta(months=1)
        return current_date

    def get_csv_head_columns(self) -> list:
        """Generates CSV headers dynamically."""
        metric_name = self.config.first.metric
        definition = response_mapper.get_metric_definition(metric_name)
        field_names = definition.get_field_names()

        metric_columns = util.convert_to_comparison_schema_with_prefixes_interleaved_order(
            field_names, "first_", "second_"
        )
        return util.get_dataclass_field_names(HeadFields) + metric_columns

    def get_csv_file_name(self, class_name: str) -> str:
        """Generates CSV filename dynamically."""
        return util.get_file_name(
            prefix=f"{self.compare_type.value}-{self.config.first.metric}-{util.snake_to_kebab_case(class_name)}")
