"""Safe local loading and analysis of CSV and XLSX business datasets."""
import io
import json
import re
from pathlib import Path
from typing import Dict, Optional
from starlette.concurrency import run_in_threadpool

import pandas as pd

from app_core.settings import DATASET_DIR, GROQ_API_KEY, GROQ_BASE_URL, GROQ_MODEL
from app_core.usage_tracker import record_usage

ALLOWED_SUFFIXES = {".csv", ".xlsx"}
MAX_ROWS = 100_000
MAX_COLUMNS = 100

TOOL = {
    "type": "function",
    "function": {
        "name": "analyze_dataset",
        "description": "Perform a safe, exact calculation or structured query on the selected spreadsheet.",
        "parameters": {
            "type": "object",
            "properties": {
                "operation": {"type": "string", "enum": ["overview", "aggregate", "group_by", "top_rows"]},
                "column": {"type": "string", "description": "Numeric or categorical column for aggregation/sorting."},
                "aggregation": {"type": "string", "enum": ["sum", "mean", "median", "min", "max", "count", "unique_count"]},
                "group_by": {"type": "string", "description": "Column to group results by."},
                "filter_column": {"type": "string", "description": "Optional column to filter."},
                "filter_operator": {"type": "string", "enum": ["eq", "ne", "gt", "gte", "lt", "lte", "contains"]},
                "filter_value": {"type": "string", "description": "Value used by the optional filter."},
                "descending": {"type": "boolean"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 20}
            },
            "required": ["operation"],
            "additionalProperties": False
        }
    }
}


def _safe_filename(filename: str) -> str:
    name = str(filename).replace("\\", "/").split("/")[-1]
    name = re.sub(r"[^\w.() -]+", "_", name, flags=re.UNICODE).strip(" .")[:180]
    if Path(name).suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError("Upload a CSV or XLSX spreadsheet.")
    return name


def _read_frame(path_or_bytes, suffix=None) -> pd.DataFrame:
    if isinstance(path_or_bytes, str):
        source = path_or_bytes
        suffix = Path(path_or_bytes).suffix.lower()
    elif isinstance(path_or_bytes, (bytes, bytearray)):
        source = io.BytesIO(path_or_bytes)
        suffix = suffix or (".xlsx" if bytes(path_or_bytes[:4]) == b"PK\x03\x04" else ".csv")
    elif isinstance(path_or_bytes, io.BytesIO):
        source = path_or_bytes
        suffix = suffix or (".xlsx" if path_or_bytes.getvalue()[:4] == b"PK\x03\x04" else ".csv")
    else:
        source = path_or_bytes
    try:
        frame = pd.read_excel(source, engine="openpyxl") if suffix == ".xlsx" else pd.read_csv(source, encoding="utf-8-sig", low_memory=False)
    except UnicodeDecodeError:
        if isinstance(source, io.BytesIO):
            raise ValueError("CSV must be saved as UTF-8 so its text can be read correctly.")
        frame = pd.read_csv(source, encoding="latin-1", low_memory=False)
    except Exception as exc:
        raise ValueError("Could not read this spreadsheet. Check that it is a valid CSV or XLSX file.") from exc
    if frame.empty:
        raise ValueError("This spreadsheet has no data rows.")
    if len(frame) > MAX_ROWS or len(frame.columns) > MAX_COLUMNS:
        raise ValueError(f"For this local version, spreadsheets are limited to {MAX_ROWS:,} rows and {MAX_COLUMNS} columns.")
    frame.columns = [str(column).strip() for column in frame.columns]
    if any(not column for column in frame.columns) or len(set(frame.columns)) != len(frame.columns):
        raise ValueError("Every spreadsheet column must have a unique, non-empty header.")
    return frame


def save_dataset(filename: str, content: bytes) -> Dict:
    safe_name = _safe_filename(filename)
    if not content:
        raise ValueError("The selected file is empty.")
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    target = DATASET_DIR / safe_name
    # Validate before replacing a previously uploaded dataset.
    frame = _read_frame(content, Path(safe_name).suffix.lower())
    temp = target.with_suffix(target.suffix + ".uploading")
    temp.write_bytes(content)
    temp.replace(target)
    return _frame_info(safe_name, frame)


def _frame_info(filename: str, frame: pd.DataFrame) -> Dict:
    return {"filename": filename, "rows": int(len(frame)), "columns": int(len(frame.columns)),
            "column_names": [str(value) for value in frame.columns]}


def list_datasets():
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    found = []
    for path in sorted(DATASET_DIR.iterdir(), key=lambda item: item.name.casefold()):
        if path.is_file() and path.suffix.lower() in ALLOWED_SUFFIXES:
            try:
                found.append(_frame_info(path.name, _read_frame(str(path))))
            except ValueError:
                continue
    return found


def delete_dataset(filename: str) -> None:
    safe_name = _safe_filename(filename)
    target = DATASET_DIR / safe_name
    if target.is_file():
        target.unlink()


def _column(frame: pd.DataFrame, name: Optional[str]) -> str:
    if not name or name not in frame.columns:
        raise ValueError(f"Choose a valid column. Available columns: {', '.join(frame.columns)}")
    return name


def _apply_filter(frame: pd.DataFrame, args: Dict) -> pd.DataFrame:
    name = args.get("filter_column")
    if not name:
        return frame
    name = _column(frame, name)
    value = args.get("filter_value", "")
    operator = args.get("filter_operator", "eq")
    series = frame[name]
    if operator == "contains":
        return frame[series.astype("string").str.contains(str(value), case=False, na=False, regex=False)]
    numeric = pd.api.types.is_numeric_dtype(series)
    if not numeric and operator in {"gt", "gte", "lt", "lte"}:
        raise ValueError(f"Ordering filters need a numeric column; {name} is not numeric.")
    compare = pd.to_numeric(series, errors="coerce") if numeric else series.astype("string").str.strip().str.casefold()
    expected = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0] if numeric else str(value).strip().casefold()
    if numeric and pd.isna(expected):
        raise ValueError(f"Filter value for {name} must be numeric.")
    operations = {"eq": lambda: compare == expected, "ne": lambda: compare != expected,
                  "gt": lambda: compare > expected, "gte": lambda: compare >= expected,
                  "lt": lambda: compare < expected, "lte": lambda: compare <= expected}
    if operator not in operations:
        raise ValueError("Unsupported filter operator.")
    return frame[operations[operator]()]


def execute_analysis(filename: str, args: Dict) -> Dict:
    safe_name = _safe_filename(filename)
    path = DATASET_DIR / safe_name
    if not path.is_file():
        raise ValueError("That dataset is no longer in the workspace. Upload it again or select another file.")
    frame = _apply_filter(_read_frame(str(path)), args)
    operation = args.get("operation", "overview")
    result = {"dataset": safe_name, "operation": operation, "matching_rows": int(len(frame))}
    if operation == "overview":
        result.update({"total_rows": int(frame.shape[0]), "columns": _frame_info(safe_name, frame)["column_names"],
                       "missing_values": {str(key): int(value) for key, value in frame.isna().sum().items() if value},
                       "numeric_summary": frame.select_dtypes(include="number").describe().round(3).fillna(0).to_dict()})
    elif operation == "aggregate":
        name = _column(frame, args.get("column"))
        series = frame[name]
        method = args.get("aggregation", "sum")
        functions = {"sum": lambda: series.sum(), "mean": lambda: series.mean(),
                    "median": lambda: series.median(), "min": lambda: series.min(),
                    "max": lambda: series.max(), "count": lambda: int(series.count()),
                    "unique_count": lambda: int(series.nunique(dropna=True))}
        if method not in functions:
            raise ValueError("Unsupported aggregation.")
        if method not in ("count", "unique_count") and not pd.api.types.is_numeric_dtype(series):
            raise ValueError(f"{method} needs a numeric column; {name} is not numeric.")
        value = functions[method]()
        result.update({"column": name, "aggregation": method, "value": value.item() if hasattr(value, "item") else value})
    elif operation == "group_by":
        group = _column(frame, args.get("group_by"))
        limit = min(max(int(args.get("limit", 10)), 1), 20)
        if args.get("column"):
            name = _column(frame, args["column"])
            method = args.get("aggregation", "sum")
            if method not in {"sum", "mean", "median", "min", "max", "count", "unique_count"}:
                raise ValueError("Unsupported aggregation.")
            if method not in ("count", "unique_count") and not pd.api.types.is_numeric_dtype(frame[name]):
                raise ValueError(f"{method} needs a numeric column; {name} is not numeric.")
            aggregation = "nunique" if method == "unique_count" else method
            values = frame.groupby(group, dropna=False)[name].agg(aggregation).sort_values(ascending=not args.get("descending", True)).head(limit)
            result.update({"group_by": group, "column": name, "aggregation": method,
                           "values": [{"group": str(key), "value": val.item() if hasattr(val, "item") else val} for key, val in values.items()]})
        else:
            values = frame.groupby(group, dropna=False).size().sort_values(ascending=not args.get("descending", True)).head(limit)
            result.update({"group_by": group, "aggregation": "count", "values": [{"group": str(key), "value": int(val)} for key, val in values.items()]})
    elif operation == "top_rows":
        name = _column(frame, args.get("column"))
        limit = min(max(int(args.get("limit", 10)), 1), 20)
        visible_columns = list(frame.columns[:12])
        if name not in visible_columns:
            visible_columns.append(name)
        result.update({"sorted_by": name, "descending": bool(args.get("descending", True)),
                       "rows": json.loads(frame.sort_values(name, ascending=not args.get("descending", True), na_position="last").head(limit)[visible_columns].to_json(orient="records", date_format="iso"))})
    else:
        raise ValueError("Unsupported analysis request.")
    return result


async def plan_and_analyze(filename: str, question: str) -> Dict:
    if not GROQ_API_KEY:
        raise RuntimeError("Set GROQ_API_KEY in .env to use spreadsheet analysis.")
    safe_name = _safe_filename(filename)
    frame = await run_in_threadpool(_read_frame, str(DATASET_DIR / safe_name))
    schema = [{"name": str(column), "type": str(frame[column].dtype),
               "sample_values": [value[:120] for value in frame[column].dropna().astype(str).head(3).tolist()]}
              for column in frame.columns]
    endpoint = GROQ_BASE_URL.rstrip("/") + "/chat/completions"
    messages = [
        {"role": "system", "content": "Choose one exact, safe spreadsheet operation for the user's question. Use only the supplied column names. Use overview for general questions. Use group_by for breakdowns, aggregate for totals/averages/counts, and top_rows for ranking or examples. Never invent calculations. Call analyze_dataset."},
        {"role": "user", "content": f"Dataset: {safe_name}\nRows: {len(frame)}\nColumns and sample values: {json.dumps(schema, ensure_ascii=False)}\nQuestion: {question[:3000]}"}
    ]
    import httpx
    timeout = httpx.Timeout(90, connect=10)
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(endpoint, headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
            json={"model": GROQ_MODEL, "messages": messages, "tools": [TOOL],
                  "tool_choice": {"type": "function", "function": {"name": "analyze_dataset"}}, "temperature": 0.1})
    if response.is_error:
        raise RuntimeError(f"Spreadsheet analysis planning failed ({response.status_code}): {response.text[:400]}")
    body = response.json()
    usage_call = record_usage("data", "spreadsheet_planner", body.get("model", GROQ_MODEL), body.get("usage"))
    call = body["choices"][0]["message"].get("tool_calls", [])[0]
    if call.get("function", {}).get("name") != "analyze_dataset":
        raise RuntimeError("The model did not return a spreadsheet analysis request.")
    try:
        arguments = json.loads(call["function"]["arguments"])
    except (KeyError, json.JSONDecodeError) as exc:
        raise RuntimeError("The model returned an invalid analysis request.") from exc
    result = await run_in_threadpool(execute_analysis, safe_name, arguments)
    return result, usage_call
