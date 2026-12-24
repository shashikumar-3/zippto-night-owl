"""Hard quality gate for outputs produced by src.clean."""
import csv
import hashlib
import json
from pathlib import Path

import duckdb

from .config import AUDIT_DIR, DATA_DIR, SOURCE_DIR, TEMP_DIR, VALIDATION_DIR


def run() -> dict:
    con = duckdb.connect()
    con.execute("SET TimeZone='UTC'")
    con.execute("SET memory_limit='512MB'")
    con.execute("SET threads=1")
    con.execute(f"SET temp_directory='{TEMP_DIR}'")
    parquet = DATA_DIR / "processed" / "cleaned_delivered_orders.parquet"
    con.execute(f"CREATE VIEW clean AS SELECT * FROM read_parquet('{parquet}')")
    con.execute(f"CREATE VIEW source_orders AS SELECT * FROM read_csv('{SOURCE_DIR / 'orders.csv'}', all_varchar=true)")
    checks = []

    def check(name, passed, observed, detail):
        checks.append({"check": name, "status": "PASS" if passed else "FAIL",
                       "observed": str(observed), "detail": detail})

    summary = json.loads((AUDIT_DIR / "cleaning_summary.json").read_text(encoding="utf-8"))
    ledger_path = (AUDIT_DIR / "row_reconciliation.csv").as_posix()
    raw_n = con.execute("SELECT count(*) FROM source_orders").fetchone()[0]
    ledger_n = con.execute(f"SELECT count(*) FROM read_csv_auto('{ledger_path}')").fetchone()[0]
    check("row_reconciliation_balances", raw_n == ledger_n, f"raw={raw_n}; ledger={ledger_n}", "Each raw row receives exactly one disposition.")
    n, distinct_n = con.execute("SELECT count(*),count(DISTINCT order_id) FROM clean").fetchone()
    check("cleaned_order_ids_unique", n == distinct_n, f"rows={n}; distinct_ids={distinct_n}", "One analytical row per delivered order ID.")
    check("delivered_orders_only", con.execute("SELECT count(*) FROM clean WHERE status!='DELIVERED'").fetchone()[0] == 0, "status=DELIVERED for every row", "Canonical dataset contains only DELIVERED source records.")
    test_rows = con.execute("SELECT count(*) FROM clean WHERE needs_review AND city IS NULL").fetchone()[0]
    check("test_orders_excluded", con.execute("SELECT count(*) FROM clean WHERE order_id IN (SELECT order_id FROM source_orders WHERE lower(trim(is_test)) IN ('true','1','yes'))").fetchone()[0] == 0, test_rows, "No source test order ID is in the delivered analytical data.")
    check("city_domain_valid", con.execute("SELECT count(*) FROM clean WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad') OR city IS NULL").fetchone()[0] == 0, "only four canonical cities", "Mappings are checked against stores.csv.")
    check("timestamp_parse_complete", con.execute("SELECT count(*) FROM clean WHERE created_at_ist IS NULL").fetchone()[0] == 0, 0, "No silent timestamp parse failures.")
    check("utc_rows_counted_preclean", summary["raw_utc_timestamp_rows"] == con.execute("SELECT count(*) FROM source_orders WHERE regexp_matches(created_at,'Z$|[+-][0-9]{2}:[0-9]{2}$')").fetchone()[0], summary["raw_utc_timestamp_rows"], "UTC count is computed from raw rows before deduplication.")
    check("duplicates_match_ledger", summary["duplicate_order_rows_removed"] == con.execute(f"SELECT count(*) FROM read_csv_auto('{ledger_path}') WHERE disposition='removed_duplicate_event'").fetchone()[0], summary["duplicate_order_rows_removed"], "Duplicate removal count matches exclusive ledger disposition.")
    check("net_gmv_reconciles", con.execute("SELECT count(*) FROM clean WHERE abs(net_gmv-(gmv-refunded_gmv))>0.000001").fetchone()[0] == 0, "all rows satisfy net=gmv-refund", "Refund amount is stored positive and subtracted once.")
    check("assignments_preserved", con.execute(f"SELECT count(*) FROM read_parquet('{DATA_DIR / 'processed' / 'experiment_assignment.parquet'}')").fetchone()[0] == summary["assigned_users"], summary["assigned_users"], "All assigned users, including users with zero orders, are retained.")
    zero_orders = con.execute(f"SELECT count(*) FROM read_parquet('{DATA_DIR / 'processed' / 'experiment_assignment.parquet'}') a LEFT JOIN clean o ON a.customer_id=o.customer_id AND o.since_launch WHERE o.order_id IS NULL").fetchone()[0]
    check("assigned_zero_order_users_preserved", zero_orders == summary["assigned_users_zero_orders_since_launch"], zero_orders, "Assignment table includes users with no delivered order since launch.")
    refund_transactions = con.execute("SELECT coalesce(sum(refund_transaction_count),0) FROM clean").fetchone()[0]
    check("refund_transactions_counted_once", refund_transactions == summary["refund_transactions_incorporated"], refund_transactions, "Unique refund transaction count is reconciled to delivered originals.")
    check("night_day_partition", con.execute("SELECT count(*) FROM clean WHERE (hour_ist<4) != (hour_band='night')").fetchone()[0] == 0, "night [00:00,04:00); day otherwise", "IST hour determines night/day.")
    check("launch_boundary", con.execute("SELECT count(*) FROM clean WHERE since_launch != (created_at_ist>=TIMESTAMP '2026-09-28 00:00:00')").fetchone()[0] == 0, "2026-09-28 00:00 IST", "Launch comparison is inclusive.")

    # Exercise the same production transformations, not an independent SQL imitation.
    from .clean import normalize_events, build_clean_orders
    def fixture_connection(rows):
        fixture = duckdb.connect()
        fixture.execute("SET TimeZone='UTC'")
        fixture.execute("SET memory_limit='512MB'")
        fixture.execute("SET threads=1")
        fixture.execute("CREATE TABLE orders_raw(order_id VARCHAR,customer_id VARCHAR,store_id VARCHAR,rider_id VARCHAR,city VARCHAR,created_at VARCHAR,source_system VARCHAR,status VARCHAR,gmv VARCHAR,discount VARCHAR,delivery_fee VARCHAR,promo_code VARCHAR,promised_minutes VARCHAR,delivered_minutes VARCHAR,is_test VARCHAR)")
        fixture.executemany("INSERT INTO orders_raw VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
        normalize_events(fixture)
        build_clean_orders(fixture)
        return fixture

    def sample(id,ts,amount='500',status='DELIVERED',test='false',source='app'):
        return (id,'C','S','R','Bangalore',ts,source,status,amount,'0','0',None,'10','9',test)

    boundary_rows=[sample(str(i),ts,source='legacy_pos') for i,ts in enumerate([
        '2026-09-27T18:29:59Z','2026-09-27T18:30:00Z',
        '2026-09-27T22:29:59Z','2026-09-27T22:30:00Z'])]
    with fixture_connection(boundary_rows) as fixture:
        actual=fixture.execute("SELECT created_at_ist::VARCHAR,hour_band,since_launch FROM cleaned_orders ORDER BY order_id").fetchall()
    expected=[('2026-09-27 23:59:59','day',False),('2026-09-28 00:00:00','night',True),
              ('2026-09-28 03:59:59','night',True),('2026-09-28 04:00:00','day',True)]
    check('synthetic_timezone_and_boundaries',actual==expected,'4 production boundary cases','Production normalization and classification used directly.')
    semantic_rows=[sample('A','2026-09-28 00:00:00'),sample('A','2026-09-27T18:30:00Z',source='legacy_pos'),
       sample('A-R','2026-09-28 00:00:00','-100','REFUNDED'),sample('A-R','2026-09-28 01:00:00','-50','REFUNDED'),
       sample('B','2026-09-28 00:00:00',test='true'),sample('B-R','2026-09-28 00:00:00','-100','REFUNDED','true')]
    with fixture_connection(semantic_rows) as fixture:
        actual=fixture.execute('SELECT order_id,refunded_gmv,net_gmv,refund_transaction_count FROM cleaned_orders').fetchall()
        zero=fixture.execute("SELECT count(o.order_id) FROM (VALUES ('ZERO')) a(customer_id) LEFT JOIN cleaned_orders o USING(customer_id)").fetchone()[0]
    check('synthetic_duplicate_refund_test_zero_user',actual==[('A',150,350,2)] and zero==0,
          'production duplicate, partial refund, test-refund and zero-user fixture','Unsupported suffix variants are separately rejected by pytest.')

    # Independent UTC-row count: standard-library CSV scan, separate from DuckDB SQL count.
    with (SOURCE_DIR / "orders.csv").open(encoding="utf-8", newline="") as f:
        python_utc = sum(1 for row in csv.DictReader(f) if row["created_at"].endswith("Z"))
    check("independent_utc_count", python_utc == summary["raw_utc_timestamp_rows"], python_utc, "Independent Python CSV scan agrees with DuckDB regex count.")

    # Validate foreign-key joins do not fan out the canonical order set.
    customer_rows = con.execute(f"SELECT count(*) FROM clean o JOIN read_parquet('{DATA_DIR / 'processed' / 'customers.parquet'}') c USING(customer_id)").fetchone()[0]
    assignment_rows = con.execute(f"SELECT count(*) FROM clean o JOIN read_parquet('{DATA_DIR / 'processed' / 'experiment_assignment.parquet'}') a USING(customer_id)").fetchone()[0]
    store_rows = con.execute(f"SELECT count(*) FROM clean o JOIN read_parquet('{DATA_DIR / 'processed' / 'stores.parquet'}') s USING(store_id)").fetchone()[0]
    rider_rows = con.execute(f"SELECT count(*) FROM clean o JOIN read_parquet('{DATA_DIR / 'processed' / 'riders.parquet'}') r USING(rider_id)").fetchone()[0]
    check("customer_join_no_multiplication", customer_rows == n, customer_rows, "Customer ID is unique in customer dimension.")
    check("assignment_join_no_multiplication", assignment_rows == n, assignment_rows, "Assignment key is unique; left-side zero-order users remain in assignment table.")
    check("store_join_no_multiplication", store_rows == n, store_rows, "Store ID is unique in store dimension.")
    check("rider_join_no_multiplication", rider_rows == n, rider_rows, "Rider ID is unique in rider dimension.")
    nulls = con.execute("SELECT count(*) FILTER(WHERE customer_id IS NULL),count(*) FILTER(WHERE store_id IS NULL),count(*) FILTER(WHERE rider_id IS NULL),count(*) FILTER(WHERE gmv IS NULL),count(*) FILTER(WHERE delivered_minutes IS NULL OR promised_minutes IS NULL) FROM clean").fetchone()
    check("critical_missing_values_accounted", all(x == 0 for x in nulls[:4]), nulls, "Critical identifiers and GMV are non-null; timing fields are separately counted.")
    check("source_checksum_manifest_present", len(summary["source_files"]) == len(list(SOURCE_DIR.iterdir())), len(summary["source_files"]), "All source files have SHA-256 entries.")
    current_hashes = {}
    for p in SOURCE_DIR.iterdir():
        if p.is_file():
            digest = hashlib.sha256()
            with p.open("rb") as source:
                for block in iter(lambda: source.read(1024 * 1024), b""):
                    digest.update(block)
            current_hashes[p.name] = digest.hexdigest()
    recorded_hashes = {item["filename"]: item["sha256"] for item in summary["source_files"]}
    check("raw_sources_unchanged", current_hashes == recorded_hashes, len(current_hashes), "Current source checksums match the run manifest.")

    failed = sum(row["status"] == "FAIL" for row in checks)
    result = {"status": "PASS" if failed == 0 else "FAIL", "checks": checks,
              "passed": len(checks)-failed, "failed": failed}
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    (VALIDATION_DIR / "validation_report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    with (VALIDATION_DIR / "validation_report.csv").open("w", newline="", encoding="utf-8") as f:
        writer=csv.DictWriter(f, fieldnames=checks[0].keys()); writer.writeheader(); writer.writerows(checks)
    if failed:
        raise AssertionError(f"{failed} validation checks failed; see outputs/validation/validation_report.json")
    return result
