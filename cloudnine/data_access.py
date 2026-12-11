"""Read ERP and plant tables from local CSVs (DuckDB) or Amazon Athena.

Tools only call `fetch(table, **equals)`. Table and column names are checked against an
allowlist, and values are bound as parameters, so model-supplied input never becomes SQL.
"""
from __future__ import annotations

import re
import time
from functools import lru_cache

import pandas as pd

from cloudnine.config import SETTINGS

TABLES = {
    "customers": "erp", "suppliers": "erp", "lines": "erp", "materials": "erp", "formats": "erp",
    "jobs": "erp", "job_costs": "erp", "line_schedule": "erp", "inventory": "erp",
    "supplier_parts": "erp", "purchase_orders": "erp", "supplier_bids": "erp",
    "production_daily": "ops", "downtime_events": "ops", "maintenance_log": "ops",
    "inspection_capper_hourly": "ops", "telemetry_capper_1min": "ops",
    "closure_lots": "ops", "inspection_photos": "ops", "action_register": "ops",
}
_IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")

# Last SQL statements run, so the UI can show them as evidence.
QUERY_LOG: list[dict] = []


def _check(table: str, cols: list[str]) -> None:
    if table not in TABLES:
        raise ValueError(f"Unknown table '{table}'")
    for c in cols:
        if not _IDENT.match(c):
            raise ValueError(f"Bad column name '{c}'")


def _sql(table: str, cols: list[str]) -> str:
    where = " AND ".join(f"{c} = ?" for c in cols)
    return f"SELECT * FROM {table}" + (f" WHERE {where}" if where else "")


def fetch(table: str, _log: bool = True, **equals) -> pd.DataFrame:
    """_log=False keeps UI display queries out of the agent's query log."""
    cols = list(equals)
    _check(table, cols)
    sql = _sql(table, cols)
    params = [equals[c] for c in cols]
    engine = "athena" if SETTINGS.data_mode == "aws" else "duckdb"
    t0 = time.time()
    df = _athena(sql, params) if engine == "athena" else _duck(table, sql, params)
    if _log:
        QUERY_LOG.append({"engine": engine, "sql": sql, "params": params, "rows": len(df),
                          "ms": int((time.time() - t0) * 1000)})
        del QUERY_LOG[:-50]
    return df


# ---------------------------------------------------------------- local (DuckDB over CSV)
@lru_cache(maxsize=None)
def _frame(table: str) -> pd.DataFrame:
    path = SETTINGS.data_dir / TABLES[table] / f"{table}.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run: python -m generator.generate")
    return pd.read_csv(path, keep_default_na=True)


def _duck(table: str, sql: str, params: list) -> pd.DataFrame:
    import duckdb
    con = duckdb.connect()
    con.register(table, _frame(table))
    return con.execute(sql, params).df()


# ---------------------------------------------------------------- AWS (Athena over S3)
def _literal(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


_CASTS = {"integer": int, "bigint": int, "smallint": int, "tinyint": int,
          "double": float, "float": float, "real": float, "decimal": float,
          "boolean": lambda s: s.lower() == "true"}


def _athena(sql: str, params: list) -> pd.DataFrame:
    import boto3
    ath = boto3.client("athena", region_name=SETTINGS.region)
    kwargs = {"QueryString": sql, "WorkGroup": SETTINGS.athena_workgroup,
              "QueryExecutionContext": {"Database": SETTINGS.athena_database}}
    if params:
        kwargs["ExecutionParameters"] = [_literal(p) for p in params]
    if SETTINGS.athena_output:
        kwargs["ResultConfiguration"] = {"OutputLocation": SETTINGS.athena_output}
    qid = ath.start_query_execution(**kwargs)["QueryExecutionId"]
    while True:
        st = ath.get_query_execution(QueryExecutionId=qid)["QueryExecution"]["Status"]
        if st["State"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(0.4)
    if st["State"] != "SUCCEEDED":
        raise RuntimeError(f"Athena query {st['State']}: {st.get('StateChangeReason', '')}")
    rows, cols, types, token, first = [], None, None, None, True
    while True:
        kw = {"QueryExecutionId": qid, **({"NextToken": token} if token else {})}
        res = ath.get_query_results(**kw)
        if cols is None:
            meta = res["ResultSet"]["ResultSetMetadata"]["ColumnInfo"]
            cols = [m["Name"] for m in meta]
            types = [m["Type"] for m in meta]
        data = res["ResultSet"]["Rows"]
        if first:
            data, first = data[1:], False  # header row
        for r in data:
            vals = []
            for cell, ty in zip(r["Data"], types):
                v = cell.get("VarCharValue")
                vals.append(None if v is None else _CASTS.get(ty, str)(v))
            rows.append(vals)
        token = res.get("NextToken")
        if not token:
            break
    return pd.DataFrame(rows, columns=cols)
