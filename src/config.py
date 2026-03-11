import os
import ast
import yaml
from src.enum.environment import Environment
from src.service.io_service import IOService
from src.helper.log_helper import get_log_level, get_logger


def load_environment_config() -> None:
    env = os.getenv('ENV')
    env_file = f".env.{env.lower()}" if env else ".env"
    IOService.load_env(env_file)


load_environment_config()

ENV = os.getenv('ENV')
VALID_ENVIRONMENTS = Environment.get_all()
if ENV not in VALID_ENVIRONMENTS:
    raise ValueError(f'Environment value {ENV} is not supported. Supported values: {VALID_ENVIRONMENTS}')

IS_PRODUCTION = Environment.check_is_production(ENV)

# Logging configuration.
LOG_LEVEL = str(os.getenv('LOG_LEVEL', 'INFO'))
logger = get_logger(get_log_level(LOG_LEVEL))

# API Configuration (from .env)
API_BASE_URL = os.getenv('API_BASE_URL', '')
API_AUTH_HEADER_NAME = os.getenv('API_AUTH_HEADER_NAME', 'Authorization')
API_AUTH_KEY = os.getenv('API_AUTH_KEY', '')

# Entity Configuration
ENTITY_DISCOVERY_MODE = os.getenv('ENTITY_DISCOVERY_MODE', 'static')
ENTITY_LIST: list = ast.literal_eval(os.getenv('ENTITY_LIST', "[]"))
ENTITY_API_URL = os.getenv('ENTITY_API_URL', '')
ENTITY_API_HEADER_NAME = os.getenv('ENTITY_API_HEADER_NAME', '')
ENTITY_API_HEADER_VALUE = os.getenv('ENTITY_API_HEADER_VALUE', '')
_test_entity_raw = os.getenv('TEST_ENTITY_LIST', '').strip()
TEST_ENTITY_LIST: list = ast.literal_eval(_test_entity_raw) if _test_entity_raw else []

# Storage Configuration
STORAGE_BACKEND = os.getenv('STORAGE_BACKEND', 'local')

# S3 Configuration (optional, only if STORAGE_BACKEND=s3)
S3_BUCKET = os.getenv('S3_BUCKET', '')
S3_BASE_PATH = os.getenv('S3_BASE_PATH', 'analytics')
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')

# Extra Parameters
DEFAULT_EXTRA_PARAMS = os.getenv('DEFAULT_EXTRA_PARAMS', '1,7,14,30')


def _resolve_env_vars(value):
    """Recursively resolve ${VAR} references in YAML values."""
    if isinstance(value, str) and value.startswith('${') and value.endswith('}'):
        env_var = value[2:-1]
        return os.getenv(env_var, '')
    elif isinstance(value, dict):
        return {_resolve_env_vars(k): _resolve_env_vars(v) for k, v in value.items()}
    elif isinstance(value, list):
        return [_resolve_env_vars(item) for item in value]
    return value


def load_yaml_config(file_path: str) -> dict:
    """Load a YAML config file and resolve environment variable references."""
    try:
        with open(file_path, 'r') as f:
            raw = yaml.safe_load(f)
        return _resolve_env_vars(raw) if raw else {}
    except FileNotFoundError:
        logger.warning(f"Config file not found: {file_path}. Using defaults.")
        return {}
    except yaml.YAMLError as e:
        raise ValueError(f"Error parsing YAML config {file_path}: {e}")


# Load YAML configurations
METRICS_CONFIG = load_yaml_config('config/metrics.yaml')
ENDPOINTS_CONFIG = load_yaml_config('config/endpoints.yaml')
