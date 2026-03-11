import calendar
from datetime import datetime, timedelta


def get_formatted_current_date_time():
    """
    Returns the current date and time formatted as 'YYYY-MM-DD-HH-MM-SS'.

    @return: A string representing the current date and time.
    """
    current_datetime = datetime.now()
    return current_datetime.strftime("%Y-%m-%d-%H-%M-%S")


def get_current_calendar_date():
    """
    Returns the current calendar date formatted as 'YYYY-MM-DD'.

    @return: A string representing the current date.
    """
    current_datetime = datetime.now()
    return current_datetime.strftime("%Y-%m-%d")


def get_yesterdays_calendar_date():
    """
    Returns yesterday's calendar date formatted as 'YYYY-MM-DD'.

    @return: A string representing yesterday's date.
    """
    yesterday = datetime.now() - timedelta(days=1)
    formatted_date = yesterday.strftime("%Y-%m-%d")
    return formatted_date


def convert_ymd_to_ym(date_str: str):
    """
    Converts a date string from 'YYYY-MM-DD' format to 'YYYY-MM' format.

    @param date_str: The date string in 'YYYY-MM-DD' format.
    @return: A string representing the month and year.
    """
    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
    month_year = date_obj.strftime('%Y-%m')
    return month_year


def convert_date_to_ymd(date_time: datetime):
    return date_time.strftime("%Y-%m-%d")


def convert_to_slash_date(date_time: str):
    try:
        day, month, year = date_time.split("-")
        return f"{year}/{month}/{day}"
    except ValueError:
        raise ValueError(f"Invalid date format. Expected DD-MM-YYYY. Datetime: {date_time}")
