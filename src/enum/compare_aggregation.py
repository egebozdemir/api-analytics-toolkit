from enum import Enum


class CompareAggregation(Enum):
    DAILY = 'daily'
    MONTHLY = 'monthly'
    DATE_RANGE = 'date_range'
