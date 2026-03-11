from enum import Enum


class Environment(Enum):
    STAGING = 'STAGING'
    PRODUCTION = 'PRODUCTION'

    @staticmethod
    def get_all() -> list[str]:
        return [e.value for e in Environment]

    @staticmethod
    def check_is_production(env: str) -> bool:
        return env == Environment.PRODUCTION.value
