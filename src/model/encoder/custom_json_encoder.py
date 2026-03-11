import json
from enum import Enum


class CustomJSONEncoder(json.JSONEncoder):
    """Custom JSON encoder that converts Enums to their values."""

    def default(self, obj):
        if isinstance(obj, Enum):
            return obj.value  # Convert Enum to its string representation
        return super().default(obj)
