import argparse
import json
import logging
from dataclasses import is_dataclass

from src.enum.script import Script
from src.config import LOG_LEVEL
from src.helper import log_helper, util
from src.model.config.app_config import AppConfig


def main():
    """Main function to execute the script with a given config."""
    log_helper.get_logger(log_helper.get_log_level(LOG_LEVEL))

    parser = argparse.ArgumentParser(description="Runs script with given config.")
    parser.add_argument("--config", type=str, help="Config as a JSON", required=True)
    args = parser.parse_args()

    config = parse_config(args.config)
    execute_script(config)


def execute_script(app_config: AppConfig):
    """Executes the script based on the provided config."""
    logging.info(f"Execution start with config:\n{util.dataclass_to_json(app_config)}")

    script_name = app_config.script
    script_class = Script.get_script_class(script_name)
    script_config = app_config.script_config

    if isinstance(script_config, list):
        for single_config in script_config:
            script_class(single_config).handler()
    else:
        script_class(script_config).handler()


def parse_config(config_args: str) -> AppConfig:
    """Parses a JSON string into a single AppConfig dataclass."""
    if not config_args:
        raise ValueError("No config provided! Use --config with a valid JSON string.")

    try:
        config_data = json.loads(config_args)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON format: {e}")

    return parse_single_config(config_data)


def parse_single_config(config: dict) -> AppConfig:
    """Parses a single JSON object into an AppConfig dataclass."""
    script_name = config.get("script")
    if not script_name:
        raise ValueError("Missing 'script' key in configuration.")

    script_config_class = Script.get_script_config(script_name)
    if not is_dataclass(script_config_class):
        raise ValueError(f"Provided script_config_class {script_config_class} is not a valid dataclass.")

    raw_script_config = config.get("script_config")
    if raw_script_config is None:
        raise ValueError("Missing 'script_config' key in configuration.")

    if isinstance(raw_script_config, list):
        script_config = [util.dict_to_dataclass(script_config_class, item) for item in raw_script_config]
    else:
        script_config = util.dict_to_dataclass(script_config_class, raw_script_config)

    return AppConfig(script=script_name, script_config=script_config)


if __name__ == "__main__":
    main()
