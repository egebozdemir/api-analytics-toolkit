# API Analytics Toolkit

A fully config-driven analytics data pipeline that works with **any** API. Define your endpoints, metrics, response mappings, entities, and storage — all through YAML configuration files and environment variables, without changing any Python code.

## Quick Start

1. **Copy the environment template:**
  ```bash
   cp .env.template .env
  ```
2. **Edit `.env`** with your API configuration:
  - `API_BASE_URL` — your API base URL
  - `API_AUTH_HEADER_NAME` / `API_AUTH_KEY` — authentication
  - `ENTITY_DISCOVERY_MODE` — `static` (env var list) or `api` (discovery endpoint)
  - `STORAGE_BACKEND` — `local` or `s3`
3. **Define your metrics** in `config/metrics.yaml`
4. **Run with Docker Compose:**
  ```bash
   SCRIPT_CONFIG='{"script":"exporter","script_config":{"date":"2024-01-15"}}' docker-compose up
  ```
   Or run directly:

## Configuration

### Environment Variables (`.env`)


| Variable                | Description                                  | Default         |
| ----------------------- | -------------------------------------------- | --------------- |
| `ENV`                   | Environment (`STAGING` / `PRODUCTION`)       | Required        |
| `LOG_LEVEL`             | Logging level (`DEBUG` / `INFO` / `ERROR`)   | `INFO`          |
| `API_BASE_URL`          | Base URL for the analytics API               | Required        |
| `API_AUTH_HEADER_NAME`  | Name of the authentication header            | `Authorization` |
| `API_AUTH_KEY`          | API authentication key                       | Required        |
| `ENTITY_DISCOVERY_MODE` | Entity discovery mode (`static` / `api`)     | `static`        |
| `ENTITY_LIST`           | Static list of entities (Python list syntax) | `[]`            |
| `STORAGE_BACKEND`       | Storage backend (`local` / `s3`)             | `local`         |
| `DEFAULT_EXTRA_PARAMS`  | Default extra params passed to API           | `1,7,14,30`     |


### Metrics Configuration (`config/metrics.yaml`)

Each metric defines:

- **endpoint** — which API endpoint to call
- **identifier** — field used for merging/deduplication (null for single-row)
- **response_root** — JSON path to extract data from the response
- **response_type** — `object` (single item), `array` (list), or `timeseries` (date-keyed)
- **fields** — list of field definitions with name, type, path, and optional transform

Example:

```yaml
metrics:
  my_metric:
    endpoint: data
    identifier: "id"
    response_root: "results"
    response_type: "array"
    fields:
      - name: id
        type: str
        path: ["itemId"]
      - name: value
        type: float
        path: ["metrics", "value"]
        transform: "round_2"
      - name: entity
        type: str
```

### Supported Transforms


| Transform               | Description                                 |
| ----------------------- | ------------------------------------------- |
| `percentage_to_decimal` | `"75%"` → `0.75`                            |
| `split_space_first`     | `"123.45 USD"` → `"123.45"`                 |
| `split_space_last`      | `"123.45 USD"` → `"USD"`                    |
| `to_number`             | Integer → `"123.00"` formatted string       |
| `round_N`               | Round to N decimal places (e.g., `round_4`) |


### Endpoints Configuration (`config/endpoints.yaml`)

Defines API URL patterns, default parameters, headers, entity discovery, and storage settings. Uses `${ENV_VAR}` syntax to reference environment variables.

## Scripts

### Exporter

Fetches all metrics for all entities and exports to CSV files.

```json
{"script": "exporter", "script_config": {"date": "2024-01-15"}}
```

### Comparer

Compares two experiment configurations side-by-side.

```json
{
  "script": "comparer",
  "script_config": {
    "first": {"metric": "summary", "start_date": "2024-01-01", "end_date": "2024-01-31", "aggregation": "date_range", "version": "v5"},
    "second": {"metric": "summary", "start_date": "2024-02-01", "end_date": "2024-02-28", "aggregation": "date_range", "version": "v5"},
    "comparison_type": "date_comparison"
  }
}
```

### Loader

Load testing tool that sends configurable numbers of randomized API requests.

```json
{
  "script": "loader",
  "script_config": {
    "total_requests": 100,
    "metrics": ["summary", "chart"],
    "entities": ["entity1"]
  }
}
```

## Storage Backends

### Local Storage (default)

Files are stored in `./output/` directory.

### S3 Storage

Set `STORAGE_BACKEND=s3` and configure `S3_BUCKET`, `S3_BASE_PATH`, `AWS_REGION`.

### Adding New Backends

Implement the `StorageBackend` interface in `src/service/storage/` and register it in `StorageFactory`.

## Adding New Metrics

1. Add a new entry to `config/metrics.yaml` with endpoint, identifier, response mapping, and fields
2. That's it — the exporter, comparer, and loader will automatically pick up the new metric

## Project Structure

```
├── config/
│   ├── metrics.yaml          # Metric definitions and response field mappings
│   └── endpoints.yaml        # API endpoint configs, entity discovery, storage
├── src/
│   ├── config.py             # Reads .env + YAML configs
│   ├── script_runner.py      # Entry point
│   ├── enum/                 # Enumerations (generic)
│   ├── helper/               # Date, logging, and utility helpers
│   ├── model/                # Data models (dynamic metrics, API request, configs)
│   ├── script/               # Script implementations (exporter, comparer, loader)
│   └── service/              # Services (API, entity, storage, response mapper)
├── .env.template
├── docker-compose.yaml
├── Dockerfile
└── requirements.txt
```

