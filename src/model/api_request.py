from dataclasses import dataclass


@dataclass()
class ApiRequest:
    entity: str
    endpoint: str
    start_date: str
    end_date: str
    extra_params: str
