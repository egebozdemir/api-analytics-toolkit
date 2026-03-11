import logging
from collections import OrderedDict
from typing import Any, Optional

from src.helper import util


# Type mapping from YAML string types to Python types
TYPE_MAP = {
    'str': str,
    'int': int,
    'float': float,
    'bool': bool,
}


class DynamicMetric:
    """A dynamic metric record built from YAML field definitions."""

    def __init__(self, fields: dict):
        self._fields = OrderedDict(fields)

    def get(self, key, default=None):
        return self._fields.get(key, default)

    def to_dict(self) -> dict:
        return dict(self._fields)

    def get_field_names(self) -> list:
        return list(self._fields.keys())

    def __repr__(self):
        return f"DynamicMetric({dict(self._fields)})"


class MetricDefinition:
    """Holds the YAML config for a metric and knows how to parse API responses into DynamicMetric instances."""

    def __init__(self, name: str, config: dict):
        self.name = name
        self.endpoint = config.get('endpoint', name)
        self.identifier = config.get('identifier')
        self.response_root = config.get('response_root', '')
        self.response_type = config.get('response_type', 'array')
        self.fields_config = config.get('fields', [])

    def get_field_names(self) -> list[str]:
        return [f['name'] for f in self.fields_config]

    def get_identifier(self) -> Optional[str]:
        return self.identifier

    def parse_response(self, response: dict, entity: str) -> list[DynamicMetric]:
        """Parse an API response into a list of DynamicMetric instances."""
        if response is None:
            return []

        if self.response_type == 'timeseries':
            return self._parse_timeseries(response, entity)
        elif self.response_type == 'object':
            return self._parse_object(response, entity)
        elif self.response_type == 'array':
            return self._parse_array(response, entity)
        else:
            logging.warning(f"Unknown response_type '{self.response_type}' for metric '{self.name}'")
            return []

    def _navigate_to_root(self, response: dict) -> Any:
        """Navigate to the response_root path in the response dict."""
        if not self.response_root:
            return response

        current = response
        for key in self.response_root.split('.'):
            if isinstance(current, dict):
                current = current.get(key, {})
            else:
                return None
        return current

    def _extract_field_value(self, item: dict, field_config: dict) -> Any:
        """Extract and transform a single field value from a response item."""
        path = field_config.get('path')
        transform = field_config.get('transform')
        field_type = TYPE_MAP.get(field_config.get('type', 'str'), str)

        if path is None:
            return None

        raw_value = util.get_nested_value(item, path)
        if raw_value is None:
            return None

        value = self._apply_transform(raw_value, transform)
        return util.convert_value(value, field_type)

    def _apply_transform(self, value: Any, transform: Optional[str]) -> Any:
        """Apply a named transform to a value."""
        if transform is None:
            return value

        try:
            if transform == 'percentage_to_decimal':
                return util.convert_percentage_to_decimal(str(value))
            elif transform == 'split_space_first':
                return str(value).split(' ')[0]
            elif transform == 'split_space_last':
                return str(value).split(' ')[-1]
            elif transform == 'to_number':
                return util.convert_int_to_number(value)
            elif transform.startswith('round_'):
                digits = int(transform.split('_')[1])
                return round(float(value), digits)
            else:
                logging.warning(f"Unknown transform '{transform}' for metric '{self.name}'")
                return value
        except Exception as e:
            logging.warning(f"Transform '{transform}' failed on value '{value}': {e}")
            return value

    def _parse_object(self, response: dict, entity: str) -> list[DynamicMetric]:
        """Parse a single-object response (e.g., summary)."""
        data = self._navigate_to_root(response)
        if not data or (isinstance(data, dict) and not data):
            return []

        # Check for empty data (e.g., summary with no revenue)
        if isinstance(data, dict):
            first_path_field = next((f for f in self.fields_config if f.get('path')), None)
            if first_path_field:
                test_val = util.get_nested_value(data, first_path_field['path'])
                if test_val is None:
                    return []

        fields_dict = OrderedDict()
        for field_config in self.fields_config:
            name = field_config['name']
            if name == 'entity':
                fields_dict[name] = entity
            else:
                fields_dict[name] = self._extract_field_value(data, field_config)

        return [DynamicMetric(fields_dict)]

    def _parse_array(self, response: dict, entity: str) -> list[DynamicMetric]:
        """Parse an array response (e.g., campaigns, products, categories)."""
        data = self._navigate_to_root(response)
        if not data or not isinstance(data, list) or len(data) == 0:
            return []

        results = []
        for item in data:
            fields_dict = OrderedDict()
            for field_config in self.fields_config:
                name = field_config['name']
                if name == 'entity':
                    fields_dict[name] = entity
                else:
                    fields_dict[name] = self._extract_field_value(item, field_config)
            results.append(DynamicMetric(fields_dict))

        return results

    def _parse_timeseries(self, response: dict, entity: str) -> list[DynamicMetric]:
        """Parse a timeseries response where keys are metric names and sub-keys are dates."""
        data = self._navigate_to_root(response)
        if not data or not isinstance(data, dict) or len(data) == 0:
            return []

        # Check if all values are empty lists
        if all(isinstance(v, list) and len(v) == 0 for v in data.values()):
            return []

        # Get all dates from the first non-empty metric
        days = list(next(iter(data.values()), {}).keys())

        results = []
        for day in days:
            fields_dict = OrderedDict()
            for field_config in self.fields_config:
                name = field_config['name']
                if name == 'entity':
                    fields_dict[name] = entity
                elif name == 'day' or name == self.identifier:
                    fields_dict[name] = day
                else:
                    path = field_config.get('path')
                    transform = field_config.get('transform')
                    field_type = TYPE_MAP.get(field_config.get('type', 'str'), str)

                    if path:
                        raw_value = util.get_nested_value(data, path + [day])
                        if raw_value is not None:
                            value = self._apply_transform(raw_value, transform)
                            fields_dict[name] = util.convert_value(value, field_type)
                        else:
                            fields_dict[name] = None
                    else:
                        fields_dict[name] = None

            results.append(DynamicMetric(fields_dict))

        return results
