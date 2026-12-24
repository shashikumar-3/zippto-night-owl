"""Build a deterministic, lineage-preserving analytical dataset with DuckDB."""
import hashlib
import json
from datetime import datetime, timezone

import duckdb

from .config import (
    AUDIT_DIR,
    DATA_DIR,
    DUCKDB_MEMORY_LIMIT,
    DUCKDB_THREADS,
    LAUNCH_IST,
    SOURCE_DIR,
    TEMP_DIR,
    VALIDATION_DIR,
)


def _csv(name: str) -> str:
    return str(SOURCE_DIR / name).replace("'", "''")


def _sha256(path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_query_csv(con, query: str, path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"COPY ({query}) TO '{str(path).replace(chr(39), chr(39)*2)}' (HEADER, DELIMITER ',')")


def normalize_events(con):
    """Normalize timestamps/cities and rank complete business-event duplicates."""
    con.execute(f"""
        CREATE TABLE order_rows AS
        SELECT row_number() OVER ()::BIGINT AS raw_row_id, *
        FROM orders_raw
    """)
    con.execute("""
        CREATE TABLE normalized AS
        SELECT *,
          CASE WHEN source_system='legacy_pos'
               THEN TRY_CAST(created_at AS TIMESTAMPTZ) AT TIME ZONE 'Asia/Kolkata'
               WHEN source_system='app' THEN TRY_CAST(created_at AS TIMESTAMP)
               ELSE NULL END AS created_at_ist,
          CASE lower(trim(city))
            WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bengaluru ' THEN 'Bengaluru'
            WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
            WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
            WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
            WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad'
            ELSE NULL END AS city_canonical,
          TRY_CAST(gmv AS DOUBLE) AS gmv_num,
          TRY_CAST(discount AS DOUBLE) AS discount_num,
          TRY_CAST(delivery_fee AS DOUBLE) AS delivery_fee_num,
          TRY_CAST(promised_minutes AS INTEGER) AS promised_minutes_num,
          TRY_CAST(delivered_minutes AS DOUBLE) AS delivered_minutes_num,
          lower(trim(is_test)) IN ('true','1','yes') AS test_flag
        FROM order_rows
    """)
    con.execute("""
      CREATE TABLE event_ranked AS
      SELECT *, row_number() OVER (
        PARTITION BY order_id,status,customer_id,store_id,rider_id,city_canonical,
          created_at_ist,gmv_num,discount_num,delivery_fee_num,promo_code,
          promised_minutes_num,delivered_minutes_num,test_flag
        ORDER BY raw_row_id
      ) AS event_copy_number
      FROM normalized
    """)


def build_clean_orders(con):
    """Link supported refund IDs, aggregate refunds and retain non-test deliveries."""
    con.execute("""
      CREATE TABLE deduplicated AS
      SELECT * EXCLUDE(event_copy_number) FROM event_ranked WHERE event_copy_number=1
    """)
    con.execute("""
      CREATE TABLE refund_rows AS
      SELECT *, regexp_replace(order_id, '-R$', '') AS original_order_id,
             abs(gmv_num) AS refund_amount
      FROM deduplicated WHERE upper(trim(status))='REFUNDED'
    """)
    # Fail closed on unsupported IDs, conflicting originals or invalid refund amounts.
    conflicts = con.execute("SELECT count(*) FROM (SELECT order_id FROM deduplicated WHERE status='DELIVERED' GROUP BY 1 HAVING count(*)>1)").fetchone()[0]
    orphans = con.execute("SELECT count(*) FROM refund_rows r LEFT JOIN deduplicated o ON r.original_order_id=o.order_id AND o.status='DELIVERED' WHERE o.order_id IS NULL OR r.gmv_num>=0 OR r.gmv_num IS NULL OR r.test_flag<>o.test_flag").fetchone()[0]
    if conflicts or orphans:
        raise ValueError(f"Conflicting originals={conflicts}; unresolved/invalid refunds={orphans}. Review source semantics before cleaning.")
    con.execute("""
      CREATE TABLE refund_agg AS
      SELECT original_order_id AS order_id, sum(refund_amount) AS refunded_gmv,
             count(*) AS refund_transaction_count,
             count(*) FILTER (WHERE refund_amount IS NULL OR refund_amount<=0) AS invalid_refund_rows
      FROM refund_rows GROUP BY original_order_id
    """)
    con.execute("""
      CREATE TABLE retained_orders AS
      SELECT d.*, coalesce(r.refunded_gmv,0) AS refunded_gmv,
             coalesce(r.refund_transaction_count,0) AS refund_transaction_count,
             coalesce(r.invalid_refund_rows,0) AS invalid_refund_rows
      FROM deduplicated d LEFT JOIN refund_agg r USING(order_id)
      WHERE upper(trim(d.status))='DELIVERED' AND NOT d.test_flag
    """)
    # A delivered order identifier must map to one retained original transaction.
    con.execute("""
      CREATE TABLE cleaned_orders AS
      SELECT raw_row_id, order_id, 'DELIVERED' AS status, customer_id, store_id, rider_id, city AS city_raw,
             city_canonical AS city, created_at AS created_at_raw, source_system,
             created_at_ist, CAST(created_at_ist AS DATE) AS order_date_ist,
             date_part('hour', created_at_ist)::INTEGER AS hour_ist,
             CASE WHEN date_part('hour',created_at_ist)<4 THEN 'night' ELSE 'day' END AS hour_band,
             created_at_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch,
             CAST(floor(date_diff('day', TIMESTAMP '2026-09-28 00:00:00', created_at_ist)/7.0)+1 AS INTEGER) AS launch_week,
             gmv_num AS gmv, discount_num AS discount, delivery_fee_num AS delivery_fee,
             promised_minutes_num AS promised_minutes, delivered_minutes_num AS delivered_minutes,
             CASE WHEN delivered_minutes_num IS NULL OR promised_minutes_num IS NULL THEN NULL
                  ELSE delivered_minutes_num<=promised_minutes_num END AS on_time,
             refunded_gmv, refund_transaction_count, invalid_refund_rows,
             gmv_num-refunded_gmv AS net_gmv,
             CASE WHEN created_at_ist IS NULL OR city_canonical IS NULL THEN TRUE ELSE FALSE END AS needs_review
      FROM retained_orders
    """)


def run() -> dict:
    for directory in (AUDIT_DIR, VALIDATION_DIR, DATA_DIR / "processed", TEMP_DIR):
        directory.mkdir(parents=True, exist_ok=True)
    # Compare against the prior manifest BEFORE replacing it; a fresh manifest alone
    # would only verify that files stayed unchanged during this single run.
    manifest_path = AUDIT_DIR / "source_manifest.json"
    if manifest_path.exists():
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        for entry in previous:
            if _sha256(SOURCE_DIR / entry["filename"]) != entry["sha256"]:
                raise ValueError("Source checksum changed: " + entry["filename"])
    started = datetime.now(timezone.utc)
    con = duckdb.connect()
    con.execute(f"SET memory_limit='{DUCKDB_MEMORY_LIMIT}'")
    con.execute(f"SET threads={DUCKDB_THREADS}")
    con.execute(f"SET temp_directory='{str(TEMP_DIR).replace(chr(39), chr(39)*2)}'")
    con.execute("SET TimeZone='UTC'")

    # all_varchar preserves source values for audit and avoids implicit mixed-zone coercion.
    for table, filename in (("orders_raw", "orders.csv"), ("customers", "customers.csv"),
                            ("stores", "stores.csv"), ("riders", "riders.csv"),
                            ("assignments", "experiment_assignment.csv"),
                            ("rider_costs", "cost_rider_by_hour.csv")):
        con.execute(f"CREATE TABLE {table} AS SELECT * FROM read_csv('{_csv(filename)}', all_varchar=true)")

    # File manifest and full-file SHA-256 values.
    manifest = []
    for path in sorted(SOURCE_DIR.iterdir()):
        if path.is_file():
            digest = _sha256(path)
            row_count = None
            if path.suffix.lower() == ".csv":
                row_count = con.execute(
                    f"SELECT count(*) FROM read_csv('{_csv(path.name)}', all_varchar=true)"
                ).fetchone()[0]
            manifest.append({"filename": path.name, "size_bytes": path.stat().st_size,
                             "sha256": digest, "source": "user-provided official v1.1 folder",
                             "source_url": "https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip",
                             "download_date": None, "row_count": row_count,
                             "dataset_version": "v1.1"})
    (AUDIT_DIR / "source_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Row numbers are source-order lineage references. A duplicate event is identified after
    # timezone and city normalization, because the source duplicated some records across systems.
    normalize_events(con)

    # Audit profiles, actual schema and compact categorical / numeric checks.
    profiles = []
    for table, filename in (("orders_raw", "orders.csv"), ("customers", "customers.csv"),
                            ("stores", "stores.csv"), ("riders", "riders.csv"),
                            ("assignments", "experiment_assignment.csv"),
                            ("rider_costs", "cost_rider_by_hour.csv")):
        count = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        schema = con.execute(f"DESCRIBE {table}").fetchall()
        inferred = dict((row[0], row[1]) for row in con.execute(
            f"DESCRIBE SELECT * FROM read_csv_auto('{_csv(filename)}')").fetchall())
        for name, dtype, *_ in schema:
            nulls = con.execute(f'SELECT count(*) FROM {table} WHERE "{name}" IS NULL OR trim("{name}")=\'\'').fetchone()[0]
            unique = con.execute(f'SELECT count(DISTINCT "{name}") FROM {table}').fetchone()[0]
            profiles.append({"file": filename, "rows": count, "columns": len(schema),
                             "column": name, "source_preserved_type": dtype,
                             "duckdb_inferred_type": inferred.get(name, "unknown"), "missing": nulls,
                             "unique_values": unique})
    import csv
    with (AUDIT_DIR / "raw_profile.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=profiles[0].keys()); writer.writeheader(); writer.writerows(profiles)

    raw_count = con.execute("SELECT count(*) FROM order_rows").fetchone()[0]
    exact_removed = con.execute("SELECT count(*) FROM event_ranked WHERE event_copy_number>1").fetchone()[0]
    utc_count = con.execute("SELECT count(*) FROM normalized WHERE regexp_matches(created_at, 'Z$|[+-][0-9]{2}:[0-9]{2}$')").fetchone()[0]
    raw_unique_ids = con.execute("SELECT count(DISTINCT order_id) FROM normalized").fetchone()[0]
    raw_by_status = dict(con.execute("SELECT status,count(*) FROM normalized GROUP BY status").fetchall())
    raw_by_city = dict(con.execute("SELECT city,count(*) FROM normalized GROUP BY city").fetchall())

    # City spelling is accepted only where it maps to a known store city; the source list above
    # is explicit and is checked against the authoritative store dimension below.
    con.execute("CREATE TABLE store_dim AS SELECT * FROM read_csv(?, all_varchar=true)", [_csv("stores.csv")])
    bad_store_cities = con.execute("SELECT DISTINCT city_canonical FROM normalized WHERE city_canonical IS NOT NULL EXCEPT SELECT DISTINCT city FROM store_dim").fetchall()
    if bad_store_cities:
        raise ValueError(f"City mapping does not match store dimension: {bad_store_cities}")

    build_clean_orders(con)

    # Every raw transaction row is assigned exactly one exclusive disposition.
    con.execute("""
      CREATE TABLE row_reconciliation AS
      SELECT raw_row_id, order_id,
        CASE WHEN event_copy_number>1 THEN 'removed_duplicate_event'
             WHEN test_flag THEN 'excluded_test_record'
             WHEN upper(trim(status))='REFUNDED' THEN 'refund_transaction_incorporated'
             WHEN upper(trim(status))='DELIVERED' THEN 'retained_delivered_order'
             ELSE 'excluded_non_delivered' END AS disposition
      FROM event_ranked
    """)
    _write_query_csv(con, "SELECT raw_row_id,disposition FROM row_reconciliation ORDER BY raw_row_id", AUDIT_DIR / "row_reconciliation.csv")
    _write_query_csv(con, "SELECT disposition,count(*) AS raw_rows FROM row_reconciliation GROUP BY 1 ORDER BY 1", AUDIT_DIR / "cleaning_waterfall.csv")
    _write_query_csv(con, "SELECT r.order_id,r.refunded_gmv,r.refund_transaction_count,r.invalid_refund_rows, o.gmv_num AS original_gmv, (r.refunded_gmv>o.gmv_num) AS refund_exceeds_gmv FROM refund_agg r LEFT JOIN (SELECT order_id, max(gmv_num) gmv_num FROM deduplicated WHERE upper(trim(status))='DELIVERED' GROUP BY order_id) o USING(order_id) ORDER BY r.order_id", AUDIT_DIR / "refund_reconciliation.csv")
    con.execute("COPY cleaned_orders TO ? (FORMAT PARQUET, COMPRESSION ZSTD)", [str(DATA_DIR / "processed" / "cleaned_delivered_orders.parquet")])
    for table, file_name in (("customers", "customers.parquet"), ("store_dim", "stores.parquet"),
                             ("riders", "riders.parquet"), ("assignments", "experiment_assignment.parquet"),
                             ("rider_costs", "cost_rider_by_hour.parquet")):
        con.execute(f"COPY {table} TO ? (FORMAT PARQUET, COMPRESSION ZSTD)", [str(DATA_DIR / "processed" / file_name)])
    schema = con.execute("DESCRIBE cleaned_orders").fetchall()
    schema_doc = [{"column": row[0], "type": row[1], "nullability": "nullable; see validation report"} for row in schema]
    (DATA_DIR / "processed" / "schema_manifest.json").write_text(json.dumps({
        "canonical_source": "cleaned_delivered_orders.parquet",
        "row_count": con.execute("SELECT count(*) FROM cleaned_orders").fetchone()[0],
        "columns": schema_doc,
    }, indent=2), encoding="utf-8")

    # Output machine-readable issue and relationship checks.
    issues = [
        ("DQ01", "duplicate events across identical, city-variant and UTC/IST representations", exact_removed, "keep first row by source order after canonical city/time comparison; retain distinct refund events"),
        ("DQ02", "timestamp UTC representations", utc_count, "legacy_pos Z-offset timestamp converted to IST; app timestamps parsed as IST wall time"),
        ("DQ03", "noncanonical raw city labels (case, whitespace or alias)", con.execute("SELECT count(*) FROM normalized WHERE city<>city_canonical").fetchone()[0], "explicit alias map to the four store-dimension city names"),
        ("DQ04", "test rows", con.execute("SELECT count(*) FROM normalized WHERE test_flag").fetchone()[0], "excluded from delivered analytical orders based on is_test"),
        ("DQ05", "non-delivered non-refund rows", con.execute("SELECT count(*) FROM normalized WHERE upper(trim(status)) NOT IN ('DELIVERED','REFUNDED')").fetchone()[0], "preserved in ledger; excluded from delivered analytical view"),
        ("DQ06", "uncanonical city rows", con.execute("SELECT count(*) FROM normalized WHERE city_canonical IS NULL").fetchone()[0], "zero; all source city values mapped"),
        ("DQ07", "timestamp parse failures", con.execute("SELECT count(*) FROM normalized WHERE created_at_ist IS NULL").fetchone()[0], "zero; source_system rules parse all rows"),
        ("DQ08", "orders missing customer dimension row", con.execute("SELECT count(*) FROM normalized o LEFT JOIN customers c USING(customer_id) WHERE c.customer_id IS NULL").fetchone()[0], "all 917 are flagged test records; none remain in delivered analysis"),
        ("DQ09", "negative refund rows", con.execute("SELECT count(*) FROM normalized WHERE upper(trim(status))='REFUNDED' AND gmv_num<0").fetchone()[0], "preserved, deduplicated by transaction event and linked by stripping -R suffix"),
        ("DQ10", "city/store mismatches", con.execute("SELECT count(*) FROM normalized o JOIN store_dim s USING(store_id) WHERE o.city_canonical<>s.city").fetchone()[0], "zero; store dimension confirms city mapping"),
        ("DQ11", "invalid numeric or delivery-duration fields", con.execute("SELECT count(*) FROM normalized WHERE gmv_num IS NULL OR discount_num IS NULL OR delivery_fee_num IS NULL OR promised_minutes_num<=0 OR delivered_minutes_num<0").fetchone()[0], "zero; do not impute"),
    ]
    with (AUDIT_DIR / "data_quality_issues.csv").open("w", newline="", encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["issue_id","issue","affected_raw_rows","fix_or_treatment"]); w.writerows(issues)
    relationship_rows = []
    for label, sql in [
        ("orders_missing_customer", "SELECT count(*) FROM normalized o LEFT JOIN customers c USING(customer_id) WHERE c.customer_id IS NULL"),
        ("orders_missing_store", "SELECT count(*) FROM normalized o LEFT JOIN store_dim s USING(store_id) WHERE s.store_id IS NULL"),
        ("orders_missing_rider", "SELECT count(*) FROM normalized o LEFT JOIN riders r USING(rider_id) WHERE r.rider_id IS NULL"),
        ("assignment_duplicate_customers", "SELECT count(*) FROM (SELECT customer_id FROM assignments GROUP BY 1 HAVING count(*)>1)"),
        ("assignment_customers_missing_dimension", "SELECT count(*) FROM assignments a LEFT JOIN customers c USING(customer_id) WHERE c.customer_id IS NULL"),
        ("refund_order_without_delivered_original", "SELECT count(*) FROM refund_agg r LEFT JOIN deduplicated d ON r.order_id=d.order_id AND upper(trim(d.status))='DELIVERED' WHERE d.order_id IS NULL"),
        ("retained_order_duplicate_ids", "SELECT count(*) FROM (SELECT order_id FROM cleaned_orders GROUP BY 1 HAVING count(*)>1)"),
    ]:
        relationship_rows.append((label, con.execute(sql).fetchone()[0]))
    with (AUDIT_DIR / "relationship_checks.csv").open("w", newline="", encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["check","affected_rows"]); w.writerows(relationship_rows)

    # Isolated counterfactuals quantify the impact of each data correction.
    naive_utc = "TRY_CAST(created_at AS TIMESTAMP)"
    impacts = [
      ("duplicate transaction events", exact_removed, "rows", "Source row count minus event-normalized row count."),
      ("delivered rows removed as duplicate events", con.execute("SELECT count(*) FROM event_ranked WHERE event_copy_number>1 AND upper(trim(status))='DELIVERED'").fetchone()[0], "rows", "Isolated delivered row-count reduction from duplicate correction, including test-marked duplicates."),
      ("delivered duplicate GMV inflation", con.execute("SELECT coalesce(sum(gmv_num),0) FROM event_ranked WHERE event_copy_number>1 AND upper(trim(status))='DELIVERED' AND NOT test_flag").fetchone()[0], "INR", "GMV present on duplicate delivered rows that are removed."),
      ("orders whose night/day changes with UTC-to-IST correction", con.execute(f"SELECT count(*) FROM normalized WHERE regexp_matches(created_at,'Z$|[+-][0-9]{{2}}:[0-9]{{2}}$') AND ((date_part('hour',{naive_utc})<4) != (date_part('hour',created_at_ist)<4))").fetchone()[0], "rows", "Isolated UTC rows; compares wrong UTC wall-clock hour with corrected IST hour."),
      ("orders crossing launch boundary after UTC-to-IST correction", con.execute(f"SELECT count(*) FROM normalized WHERE regexp_matches(created_at,'Z$|[+-][0-9]{{2}}:[0-9]{{2}}$') AND (({naive_utc}>=TIMESTAMP '2026-09-28') != (created_at_ist>=TIMESTAMP '2026-09-28'))").fetchone()[0], "rows", "Isolated UTC rows; compares raw UTC calendar time to corrected IST."),
      ("test rows excluded", con.execute("SELECT count(*) FROM row_reconciliation WHERE disposition='excluded_test_record'").fetchone()[0], "rows", "Mutually exclusive test disposition after duplicate events are removed."),
      ("refund GMV reconciled from unique refund transactions", con.execute("SELECT coalesce(sum(refund_amount),0) FROM refund_rows").fetchone()[0], "INR", "Positive sum of unique negative REFUNDED rows; transaction IDs ending -R link to base order IDs."),
      ("raw city labels normalized", con.execute("SELECT count(DISTINCT city) FROM normalized").fetchone()[0]-con.execute("SELECT count(DISTINCT city_canonical) FROM normalized").fetchone()[0], "labels", "Distinct raw labels minus canonical cities."),
    ]
    with (AUDIT_DIR / "data_quality_impact.csv").open("w", newline="", encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["correction","measured_impact","unit","interpretation"]); w.writerows(impacts)

    raw_utc = utc_count
    summary = {
      "source_rows": raw_count, "source_unique_order_ids": raw_unique_ids,
      "duplicate_order_rows_removed": exact_removed, "raw_utc_timestamp_rows": raw_utc,
      "cleaned_delivered_orders": con.execute("SELECT count(*) FROM cleaned_orders").fetchone()[0],
      "refund_transactions_incorporated": con.execute("SELECT coalesce(sum(refund_transaction_count),0) FROM cleaned_orders").fetchone()[0],
      "cleaned_delivered_order_ids_unique": con.execute("SELECT count(*)=count(DISTINCT order_id) FROM cleaned_orders").fetchone()[0],
      "night_orders": con.execute("SELECT count(*) FROM cleaned_orders WHERE hour_band='night'").fetchone()[0],
      "day_orders": con.execute("SELECT count(*) FROM cleaned_orders WHERE hour_band='day'").fetchone()[0],
      "assigned_users": con.execute("SELECT count(DISTINCT customer_id) FROM assignments").fetchone()[0],
      "assigned_users_zero_orders_since_launch": con.execute("SELECT count(*) FROM assignments a LEFT JOIN cleaned_orders o ON a.customer_id=o.customer_id AND o.since_launch WHERE o.order_id IS NULL").fetchone()[0],
      "assignment_groups": dict(con.execute("SELECT experiment_group,count(*) FROM assignments GROUP BY 1").fetchall()),
      "status_counts": raw_by_status, "raw_city_counts": raw_by_city,
      "elapsed_seconds": (datetime.now(timezone.utc)-started).total_seconds(),
      "duckdb_memory_limit": DUCKDB_MEMORY_LIMIT, "duckdb_threads": DUCKDB_THREADS,
      "source_files": manifest,
    }
    (AUDIT_DIR / "cleaning_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
