from dataclasses import dataclass, field
from src.enum.compare_aggregation import CompareAggregation
from src.enum.compare_type import ComparisonType


@dataclass
class CompareScriptConfigFields:
    metric: str
    start_date: str
    end_date: str
    aggregation: CompareAggregation
    version: str
    extra_params: str = field(default='')


@dataclass
class CompareScriptConfig:
    first: CompareScriptConfigFields
    second: CompareScriptConfigFields
    comparison_type: ComparisonType
    sleep_between_requests: float = field(default=0.3)
