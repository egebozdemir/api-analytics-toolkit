from enum import Enum


class ComparisonType(Enum):
    VERSION_COMPARISON = 'version_comparison'
    DATE_COMPARISON = 'date_comparison'

    @staticmethod
    def get_all() -> list[str]:
        return [e.value for e in ComparisonType]
