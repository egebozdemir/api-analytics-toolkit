from dataclasses import dataclass, field
from src.helper import date_helper


@dataclass
class ExportScriptConfig:
    date: str = field(default_factory=date_helper.get_yesterdays_calendar_date)
    extra_params: str = field(default='')
    sleep_between_requests: float = field(default=0.3)
