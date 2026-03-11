import json
import logging
import re
from collections import OrderedDict
from dataclasses import is_dataclass, fields, dataclass, asdict
from enum import Enum
from typing import List, Union, TypeVar, Any, Type, Dict

from src.helper import date_helper
from src.model.encoder.custom_json_encoder import CustomJSONEncoder

T = TypeVar("T", bound=Union[dataclass, dict])


def get_file_name(prefix: str):
    """
    Generates a file name with the given prefix and current timestamp.

    @param prefix: The prefix for the file name.
    @return: A string representing the file name.
    """
    current_datetime_formatted = date_helper.get_formatted_current_date_time()
    return f"{prefix}-{current_datetime_formatted}.csv"


def get_output_file_location(file_name: str):
    """
    Generates a file location of the output file.

    @param file_name: Name of the output file.
    @return: A string representing the location of the output file.
    """
    return f"output/{file_name}"


def is_json(response):
    """
    Checks if a response object contains JSON data.

    @param response: The response object to check.
    @return: True if the response contains JSON data, False otherwise.
    """
    try:
        if 'application/json' in response.headers.get('Content-Type', ''):
            response.json()
            return True
        else:
            return False
    except ValueError:
        return False


def get_nested_value(d, keys):
    """
    Retrieves a value from a nested dictionary using a list of keys.

    @param d: The dictionary to search.
    @param keys: A list of keys specifying the path to the desired value.
    @return: The value if found, None otherwise.
    """
    current_value = d
    try:
        for key in keys:
            if current_value is None or key not in current_value or current_value[key] == "":
                return None
            current_value = current_value[key]
        return current_value
    except (TypeError, KeyError):
        return None


def convert_int_to_number(value: int):
    """
    Converts an integer to a formatted string with two decimal places.

    @param value: The integer value to format.
    @return: A formatted string representing the number.
    """
    return "{:.2f}".format(value)


def convert_percentage_to_decimal(value: str):
    """
    Converts a percentage string to a decimal value.

    @param value: The percentage string (e.g., '75%').
    @return: The decimal representation of the percentage.
    """
    value_without_percent = value.strip('%')
    value_without_commas = value_without_percent.replace(',', '')
    decimal_value = float(value_without_commas.strip('%'))
    return decimal_value / 100


def snake_to_kebab_case(text: str):
    """
    Converts snake_case text to kebab-case.

    @param text: The snake_case string to convert.
    @return: The kebab-case representation of the text.
    """
    return text.replace('_', '-')


def camel_case_to_kebab_case(s):
    return re.sub(r'(?<!^)(?=[A-Z])', '-', s).lower()


def merge_head_fields(head_fields: dict, data: List[dict]) -> List[dict]:
    """Merges head_fields into each dictionary in the data list."""
    return [{**head_fields, **item} for item in data]


def convert_value(value, expected_type):
    """
    Converts the given value to the specified expected_type.

    Handles common data cleaning such as removing commas and stripping whitespace.
    Supports conversion to int, float, bool, and str (with optional CSV string escaping).
    Returns None if conversion fails or if the value is None.
    """
    if value is None:
        return None
    try:
        cleaned = str(value).replace(",", "").strip()
        if expected_type == int:
            return int(cleaned)
        elif expected_type == float:
            return float(cleaned)
        elif expected_type == bool:
            return cleaned.lower() in ("true", "1", "yes")
        elif expected_type == str:
            return escape_csv_string(cleaned)
        else:
            return value
    except Exception as e:
        logging.error(f"Conversion failed for value '{value}' to {expected_type}: {e}")
        return None


def escape_csv_string(val: str) -> str:
    """
    Escapes strings for CSV:
    - Wraps in quotes if contains comma, quote, or newline
    - Escapes internal quotes
    """
    if any(c in val for c in [",", '"', "\n"]):
        val = val.replace('"', '""')
        return f'"{val}"'
    return val


def convert_dataclass_values(cls: Type[T], data: dict) -> T:
    """
    Converts a dictionary of raw data into a dataclass instance,
    ensuring each value is cast to the appropriate field type.
    """
    if not is_dataclass(cls):
        raise ValueError("Provided class is not a dataclass.")

    kwargs = {}
    for field in fields(cls):
        expected_type = field.type
        raw_value = data.get(field.name)
        kwargs[field.name] = convert_value(raw_value, expected_type)

    return cls(**kwargs)


def convert_to_comparison_schema_with_prefixes_grouped_order(obj, first_prefix: str = '',
                                                             second_prefix: str = ''):
    """Returns a list of field names with given prefixes (without values) for any dataclass, dictionary, or list."""

    if is_dataclass(obj):
        original_fields = [field.name for field in fields(obj)]
    elif isinstance(obj, dict):
        original_fields = list(obj.keys())
    elif isinstance(obj, list):
        original_fields = obj
    else:
        raise ValueError("Input must be a dataclass instance, a dictionary, or a list of field names")

    first_prefixed = [f"{first_prefix}{field}" for field in original_fields]
    second_prefixed = [f"{second_prefix}{field}" for field in original_fields]

    return first_prefixed + second_prefixed


def convert_to_comparison_schema_with_prefixes_interleaved_order(
        obj, first_prefix: str = '', second_prefix: str = '') -> List[str]:
    """
    Returns a list of field names in interleaved order with given prefixes (without values)
    for any dataclass, dictionary, or list of field names.
    """

    if is_dataclass(obj):
        original_fields = [field.name for field in fields(obj)]
    elif isinstance(obj, dict):
        original_fields = list(obj.keys())
    elif isinstance(obj, list):
        original_fields = obj
    else:
        raise ValueError("Input must be a dataclass instance, a dictionary, or a list of field names")

    interleaved_fields = []
    for field in original_fields:
        interleaved_fields.append(f"{first_prefix}{field}")
        interleaved_fields.append(f"{second_prefix}{field}")

    return interleaved_fields


def obj_list_to_dict_list(obj_list: List) -> List[dict]:
    """Converts a list of dataclass instances or DynamicMetric objects to a list of dictionaries."""
    result = []
    for instance in obj_list:
        if is_dataclass(instance):
            result.append(asdict(instance))
        elif hasattr(instance, 'to_dict'):
            result.append(instance.to_dict())
        elif isinstance(instance, dict):
            result.append(instance)
        else:
            raise ValueError(f"Cannot convert {type(instance)} to dict")
    return result


def dataclass_list_to_dict_list(dataclass_list: List[T]) -> List[dict]:
    """Converts a list of dataclass instances to a list of dictionaries."""
    return obj_list_to_dict_list(dataclass_list)


def get_field_names(obj) -> list[str]:
    """Get field names from a dataclass or DynamicMetric or list of field name strings."""
    if is_dataclass(obj):
        return [f.name for f in fields(obj)]
    elif isinstance(obj, list):
        return obj
    elif hasattr(obj, 'get_field_names'):
        return obj.get_field_names()
    raise ValueError(f"Cannot get field names from {type(obj)}")


def get_dataclass_field_names(dataclass: T) -> list[str]:
    return get_field_names(dataclass)


def dataclass_to_json(dataclass_instance: T) -> str:
    """Converts any dataclass instance to a JSON string."""
    if not is_dataclass(dataclass_instance):
        raise ValueError("Provided object is not a dataclass instance.")

    return json.dumps(asdict(dataclass_instance), indent=4, cls=CustomJSONEncoder)


def dict_to_dataclass(dataclass_type: Type, data: dict) -> dataclass:
    """Recursively converts a dictionary into a dataclass instance, handling Enums properly."""
    if not is_dataclass(dataclass_type):
        return data

    try:
        field_types = {f.name: f.type for f in fields(dataclass_type)}
        return dataclass_type(**{
            key: dict_to_dataclass(field_types[key], value) if is_dataclass(field_types[key]) and isinstance(value,
                                                                                                             dict)
            else field_types[key](value) if isinstance(value, str) and issubclass(field_types[key], Enum)
            else value
            for key, value in data.items()
        })
    except Exception as e:
        raise ValueError(f"Error converting dict to dataclass {dataclass_type.__name__}: {e}")


def _obj_to_dict(obj):
    """Convert a dataclass, DynamicMetric, or dict to a plain dict."""
    if is_dataclass(obj):
        return asdict(obj)
    elif hasattr(obj, 'to_dict'):
        return obj.to_dict()
    elif isinstance(obj, dict):
        return obj
    return {}


def _get_ordered_fields(obj_list: list) -> list[str]:
    """Retrieve the field names in the exact order as they appear."""
    for obj in obj_list:
        if is_dataclass(obj):
            return [f.name for f in fields(obj)]
        elif hasattr(obj, 'get_field_names'):
            return obj.get_field_names()
        elif isinstance(obj, dict) and obj:
            return list(obj.keys())
    return []


def merge_dataclasses_to_json_with_prefix_grouped_order(
        first_list: List[T],
        second_list: List[T],
        identifier: Union[str, None] = None,
        first_prefix: str = "first_",
        second_prefix: str = "second_"
) -> List[dict]:
    """
    Merges two lists of dataclass/DynamicMetric instances while preserving strict field order.
    """

    first_fields = _get_ordered_fields(first_list)
    second_fields = _get_ordered_fields(second_list)

    field_template = OrderedDict()
    for field in first_fields:
        field_template[f"{first_prefix}{field}"] = ""
    for field in second_fields:
        field_template[f"{second_prefix}{field}"] = ""

    if not identifier:
        merged_list = []
        max_length = max(len(first_list), len(second_list))

        for i in range(max_length):
            merged_dict = field_template.copy()

            first_dict = _obj_to_dict(first_list[i]) if i < len(first_list) else {}
            second_dict = _obj_to_dict(second_list[i]) if i < len(second_list) else {}

            for field in first_fields:
                merged_dict[f"{first_prefix}{field}"] = first_dict.get(field, "")

            for field in second_fields:
                merged_dict[f"{second_prefix}{field}"] = second_dict.get(field, "")

            merged_list.append(dict(merged_dict))

        return merged_list

    merged_dict: Dict[Any, OrderedDict] = {}

    for item in first_list:
        item_dict = _obj_to_dict(item)
        key = item_dict.get(identifier)
        if key is not None:
            if key not in merged_dict:
                merged_dict[key] = field_template.copy()
            for field in first_fields:
                merged_dict[key][f"{first_prefix}{field}"] = item_dict.get(field, "")

    for item in second_list:
        item_dict = _obj_to_dict(item)
        key = item_dict.get(identifier)
        if key is not None:
            if key not in merged_dict:
                merged_dict[key] = field_template.copy()
            for field in second_fields:
                merged_dict[key][f"{second_prefix}{field}"] = item_dict.get(field, "")

    return [dict(entry) for entry in merged_dict.values()]


def merge_dataclasses_to_json_with_prefix_interleaved_order(
        first_list: List[T],
        second_list: List[T],
        identifier: Union[str, None] = None,
        first_prefix: str = "first_",
        second_prefix: str = "second_"
) -> List[dict]:
    """
    Merges two lists of dataclass/DynamicMetric instances while preserving strict interleaved field order.
    """

    first_fields = _get_ordered_fields(first_list)
    second_fields = _get_ordered_fields(second_list)

    interleaved_fields = OrderedDict()
    max_field_count = max(len(first_fields), len(second_fields))

    for i in range(max_field_count):
        if i < len(first_fields):
            interleaved_fields[f"{first_prefix}{first_fields[i]}"] = ""
        if i < len(second_fields):
            interleaved_fields[f"{second_prefix}{second_fields[i]}"] = ""

    if not identifier:
        merged_list = []
        max_length = max(len(first_list), len(second_list))

        for i in range(max_length):
            merged_dict = interleaved_fields.copy()

            first_dict = _obj_to_dict(first_list[i]) if i < len(first_list) else {}
            second_dict = _obj_to_dict(second_list[i]) if i < len(second_list) else {}

            for field in first_fields:
                merged_dict[f"{first_prefix}{field}"] = first_dict.get(field, "")

            for field in second_fields:
                merged_dict[f"{second_prefix}{field}"] = second_dict.get(field, "")

            merged_list.append(dict(merged_dict))

        return merged_list

    merged_dict: Dict[Any, OrderedDict] = {}

    for item in first_list:
        item_dict = _obj_to_dict(item)
        key = item_dict.get(identifier)
        if key is not None:
            if key not in merged_dict:
                merged_dict[key] = interleaved_fields.copy()
            for field in first_fields:
                merged_dict[key][f"{first_prefix}{field}"] = item_dict.get(field, "")

    for item in second_list:
        item_dict = _obj_to_dict(item)
        key = item_dict.get(identifier)
        if key is not None:
            if key not in merged_dict:
                merged_dict[key] = interleaved_fields.copy()
            for field in second_fields:
                merged_dict[key][f"{second_prefix}{field}"] = item_dict.get(field, "")

    return [dict(entry) for entry in merged_dict.values()]
