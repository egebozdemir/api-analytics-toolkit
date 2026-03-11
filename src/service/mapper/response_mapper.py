import logging

from src.config import METRICS_CONFIG
from src.model.dynamic_metric import MetricDefinition, DynamicMetric


def get_metric_definition(metric_name: str) -> MetricDefinition:
    """
    Get a MetricDefinition from the YAML config for the given metric name.

    :param metric_name: The metric name (e.g., 'summary', 'chart', 'campaign').
    :return: A MetricDefinition instance.
    """
    metrics = METRICS_CONFIG.get('metrics', {})
    metric_config = metrics.get(metric_name)

    if metric_config is None:
        raise ValueError(f"No metric definition found for '{metric_name}' in metrics.yaml")

    return MetricDefinition(name=metric_name, config=metric_config)


def get_all_metric_names() -> list[str]:
    """
    Get all metric names defined in the YAML config.

    :return: List of metric name strings.
    """
    metrics = METRICS_CONFIG.get('metrics', {})
    return list(metrics.keys())


def collect_metrics(metric_name: str, response: dict, entity: str) -> list[DynamicMetric]:
    """
    Collect metrics from an API response using the YAML-defined metric configuration.

    This is the single entry point that replaces the old collect_metrics_by_metric()
    and all the individual collect_*_metrics_in_response() functions.

    :param metric_name: The metric name (e.g., 'summary', 'chart').
    :param response: The API response data dict.
    :param entity: The entity name to attach to each record.
    :return: List of DynamicMetric instances.
    """
    if response is None:
        return []

    try:
        definition = get_metric_definition(metric_name)
        return definition.parse_response(response, entity)
    except Exception as e:
        logging.error(f"Error collecting metrics for '{metric_name}': {e}")
        return []
