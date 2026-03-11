from dataclasses import dataclass, field
from src.helper import date_helper


@dataclass
class LoaderScriptConfig:
    total_requests: int = field(default=100)
    sleep_between_requests: float = field(default=0.01)
    metrics: list[str] = field(default_factory=lambda: ['summary'])
    entities: list[str] = field(default_factory=list)
    start_date: str = field(default_factory=date_helper.get_yesterdays_calendar_date)
    end_date: str = field(default_factory=date_helper.get_yesterdays_calendar_date)
    extra_params: str = field(default='')
    version: str = field(default="v5")
    concurrent_requests: int = field(default=1)
    log_response_times: bool = field(default=True)
    ignore_errors: bool = field(default=True)
