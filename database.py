import csv
import hashlib
import json
import os
import ssl
from contextlib import contextmanager
from pathlib import Path
from typing import Any

# Python 3.15 removed legacy ssl.PROTOCOL_TLSv1* constants referenced by mysql-connector-python
for _tls_attr in ("PROTOCOL_TLSv1", "PROTOCOL_TLSv1_1", "PROTOCOL_TLSv1_2"):
    if not hasattr(ssl, _tls_attr):
        setattr(ssl, _tls_attr, ssl.PROTOCOL_TLS)

import mysql.connector

CSV_PATH = Path(__file__).resolve().parent / "bank-additional-full.csv"

# MySQL configuration (override via environment variables if needed)
MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DB = os.getenv("MYSQL_DB", "campaignpilot")

SEGMENT_DEFINITIONS = [
    ("Prior Responders", 0.00, "Customers who subscribed in a previous campaign"),
    ("Seniors & Retirees", 0.50, "Senior citizens and retirees (+0.50% FD rate bonus)"),
    ("Young Professionals", 0.00, "Age <= 35 with university or professional degree"),
    ("Broad Retail", 0.00, "General retail banking customer base"),
]


@contextmanager
def get_connection(use_db: bool = True):
    """Open a direct MySQL connection per request and close it cleanly afterward."""
    kwargs: dict[str, Any] = {
        "host": MYSQL_HOST,
        "port": MYSQL_PORT,
        "user": MYSQL_USER,
        "password": MYSQL_PASSWORD,
        "charset": "utf8mb4",
        "autocommit": False,
    }
    if use_db:
        kwargs["database"] = MYSQL_DB

    conn = mysql.connector.connect(**kwargs)
    try:
        yield conn
    finally:
        conn.close()


def check_db_health() -> tuple[bool, str]:
    """Verify MySQL connectivity without crashing app startup."""
    try:
        with get_connection(use_db=True) as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute("SELECT 1 AS ok")
                cur.fetchone()
        return True, "connected"
    except Exception as exc:
        return False, str(exc)


def _file_sha256(path: Path) -> str:
    """Compute SHA-256 hash of the CSV file to detect dataset swaps during evaluation."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _needs_schema_upgrade(cur) -> bool:
    """Check if old flat tables exist without normalized segment_id foreign keys."""
    cur.execute(
        """
        SELECT COUNT(*) AS cnt
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'customers' AND COLUMN_NAME = 'segment_id'
        """,
        (MYSQL_DB,),
    )
    has_segment_fk = cur.fetchone()["cnt"] > 0

    cur.execute(
        """
        SELECT COUNT(*) AS cnt
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'customers'
        """,
        (MYSQL_DB,),
    )
    customers_exists = cur.fetchone()["cnt"] > 0
    return customers_exists and not has_segment_fk


def init_db() -> bool:
    """Create normalized MySQL database, foreign-key tables, and sync dataset. Returns True if reloaded."""
    try:
        with get_connection(use_db=False) as root_conn:
            with root_conn.cursor(dictionary=True) as cur:
                cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DB}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            root_conn.commit()
    except Exception:
        # Free cloud MySQL hosts (e.g. Clever Cloud, FreeSQLDatabase) pre-create MYSQL_DB
        # and restrict CREATE DATABASE privileges; proceed directly to use_db=True.
        pass

    with get_connection(use_db=True) as conn:
        with conn.cursor(dictionary=True) as cur:
            if _needs_schema_upgrade(cur):
                raise RuntimeError(
                    "Legacy MySQL schema detected without normalized segment_id foreign keys. "
                    "Please back up your existing tables before upgrading the schema."
                )

            # 1. Normalized Segments Table
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS segments (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(64) NOT NULL UNIQUE,
                    senior_bonus_rate DECIMAL(4, 2) NOT NULL DEFAULT 0.00,
                    description VARCHAR(255) NOT NULL
                ) ENGINE=InnoDB
                """
            )

            for name, bonus, desc in SEGMENT_DEFINITIONS:
                cur.execute(
                    """
                    INSERT INTO segments (name, senior_bonus_rate, description)
                    VALUES (%s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        senior_bonus_rate = VALUES(senior_bonus_rate),
                        description = VALUES(description)
                    """,
                    (name, bonus, desc),
                )

            # 2. Customers Table (Normalized FK -> segments.id + CHECK constraint)
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS customers (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    segment_id INT NOT NULL,
                    name VARCHAR(120) NOT NULL DEFAULT 'Customer',
                    phone VARCHAR(24) NOT NULL DEFAULT '',
                    age INT NOT NULL,
                    job VARCHAR(64) NOT NULL,
                    marital VARCHAR(32) NOT NULL,
                    education VARCHAR(64) NOT NULL,
                    default_credit VARCHAR(32) NOT NULL,
                    housing VARCHAR(32) NOT NULL,
                    loan VARCHAR(32) NOT NULL,
                    contact VARCHAR(32) NOT NULL,
                    month VARCHAR(16) NOT NULL,
                    day_of_week VARCHAR(16) NOT NULL,
                    campaign INT NOT NULL,
                    pdays INT NOT NULL,
                    previous INT NOT NULL,
                    poutcome VARCHAR(32) NOT NULL,
                    emp_var_rate DOUBLE NOT NULL,
                    cons_price_idx DOUBLE NOT NULL,
                    cons_conf_idx DOUBLE NOT NULL,
                    euribor3m DOUBLE NOT NULL,
                    nr_employed DOUBLE NOT NULL,
                    actual_outcome TINYINT NULL,
                    CONSTRAINT fk_customers_segment
                        FOREIGN KEY (segment_id) REFERENCES segments(id)
                        ON UPDATE CASCADE ON DELETE RESTRICT,
                    CONSTRAINT chk_customer_age CHECK (age >= 17 AND age <= 120),
                    CONSTRAINT chk_customer_campaign CHECK (campaign >= 1)
                ) ENGINE=InnoDB
                """
            )

            for col_name, col_def in (
                ("name", "VARCHAR(120) NOT NULL DEFAULT 'Customer' AFTER segment_id"),
                ("phone", "VARCHAR(24) NOT NULL DEFAULT '' AFTER name"),
                ("actual_outcome", "TINYINT NULL AFTER nr_employed"),
            ):
                cur.execute(
                    """
                    SELECT COUNT(*) AS cnt FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'customers' AND COLUMN_NAME = %s
                    """,
                    (MYSQL_DB, col_name),
                )
                if cur.fetchone()["cnt"] == 0:
                    cur.execute(f"ALTER TABLE customers ADD COLUMN {col_name} {col_def}")

            # 3. Saved CMO Campaigns & Spend Analytics Table (FK -> segments.id)
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS campaigns (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(120) NOT NULL,
                    segment_id INT NULL,
                    tv_radio_spend DOUBLE NOT NULL DEFAULT 150000,
                    meta_spend DOUBLE NOT NULL DEFAULT 95000,
                    google_spend DOUBLE NOT NULL DEFAULT 120000,
                    avg_deposit DOUBLE NOT NULL DEFAULT 250000,
                    cost_per_call DOUBLE NOT NULL DEFAULT 350,
                    fixed_ops DOUBLE NOT NULL DEFAULT 25000,
                    max_calls INT NOT NULL DEFAULT 30,
                    repo_rate DOUBLE NOT NULL DEFAULT 5.50,
                    cpi DOUBLE NOT NULL DEFAULT 93.994,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    CONSTRAINT fk_campaigns_segment
                        FOREIGN KEY (segment_id) REFERENCES segments(id)
                        ON UPDATE CASCADE ON DELETE SET NULL,
                    CONSTRAINT chk_campaign_max_calls CHECK (max_calls > 0)
                ) ENGINE=InnoDB
                """
            )

            # 4. Campaign Simulations Log (FK -> campaigns.id)
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS campaign_simulations (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    campaign_id INT NULL,
                    endpoint VARCHAR(64) NOT NULL,
                    total_customers INT NOT NULL,
                    max_calls INT NOT NULL,
                    expected_subscriptions DOUBLE NOT NULL,
                    random_expected_subscriptions DOUBLE NULL,
                    estimated_difference DOUBLE NULL,
                    CONSTRAINT fk_simulations_campaign
                        FOREIGN KEY (campaign_id) REFERENCES campaigns(id)
                        ON UPDATE CASCADE ON DELETE SET NULL
                ) ENGINE=InnoDB
                """
            )

            # 5. Individual Predictions Log (FK -> customers.id)
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS predictions_log (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    customer_id INT NULL,
                    age INT NOT NULL,
                    job VARCHAR(64) NOT NULL,
                    marital VARCHAR(32) NOT NULL,
                    contact VARCHAR(32) NOT NULL,
                    prediction VARCHAR(16) NOT NULL,
                    subscription_probability DOUBLE NOT NULL,
                    model_version VARCHAR(64) NOT NULL DEFAULT 'Tuned Random Forest',
                    input_payload LONGTEXT NULL,
                    CONSTRAINT fk_predictions_customer
                        FOREIGN KEY (customer_id) REFERENCES customers(id)
                        ON UPDATE CASCADE ON DELETE SET NULL
                ) ENGINE=InnoDB
                """
            )

            for col_name, col_def in (
                ("model_version", "VARCHAR(64) NOT NULL DEFAULT 'Tuned Random Forest' AFTER subscription_probability"),
                ("input_payload", "LONGTEXT NULL AFTER model_version"),
            ):
                cur.execute(
                    """
                    SELECT COUNT(*) AS cnt FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'predictions_log' AND COLUMN_NAME = %s
                    """,
                    (MYSQL_DB, col_name),
                )
                if cur.fetchone()["cnt"] == 0:
                    cur.execute(f"ALTER TABLE predictions_log ADD COLUMN {col_name} {col_def}")

            # 6. Dataset Metadata Table
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS dataset_meta (
                    id INT PRIMARY KEY,
                    csv_hash VARCHAR(64) NOT NULL,
                    row_count INT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                ) ENGINE=InnoDB
                """
            )

            # 7. Users & Roles Table (RBAC)
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(120) NOT NULL,
                    role ENUM('analyst', 'campaign_manager', 'admin') NOT NULL,
                    api_key VARCHAR(128) NOT NULL UNIQUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB
                """
            )
            cur.execute("SELECT COUNT(*) AS cnt FROM users")
            if cur.fetchone()["cnt"] == 0:
                cur.executemany(
                    "INSERT INTO users (name, role, api_key) VALUES (%s, %s, %s)",
                    [
                        ("Demo Analyst", "analyst", os.getenv("ANALYST_API_KEY", "cp-analyst-key")),
                        ("Campaign Manager", "campaign_manager", os.getenv("MANAGER_API_KEY", "cp-manager-key")),
                        ("Platform Admin", "admin", os.getenv("ADMIN_API_KEY", "cp-admin-key")),
                    ],
                )

            # 8. Model Comparison Runs Table
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS model_runs (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    model_name VARCHAR(80) NOT NULL UNIQUE,
                    accuracy DOUBLE NOT NULL,
                    precision_score DOUBLE NOT NULL,
                    recall_score DOUBLE NOT NULL,
                    f1_score DOUBLE NOT NULL,
                    notes VARCHAR(255) NOT NULL DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB
                """
            )

            # Indexes for query performance (C5)
            for tbl, idx_name, col_name in (
                ("customers", "idx_customers_segment_id", "segment_id"),
                ("campaign_simulations", "idx_simulations_created_at", "created_at"),
            ):
                cur.execute(
                    """
                    SELECT COUNT(*) AS cnt FROM information_schema.STATISTICS
                    WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND INDEX_NAME = %s
                    """,
                    (MYSQL_DB, tbl, idx_name),
                )
                if cur.fetchone()["cnt"] == 0:
                    cur.execute(f"CREATE INDEX {idx_name} ON {tbl} ({col_name})")
        conn.commit()

    _, did_reload = sync_customers_from_csv()
    return did_reload


def _classify_segment(row: dict[str, Any]) -> str:
    """Assign a business-friendly CMO segment label to a customer row."""
    age = int(row["age"])
    if row["poutcome"] == "success":
        return "Prior Responders"
    if age >= 55 or row["job"] == "retired":
        return "Seniors & Retirees"
    if age <= 35 and row["education"] in ("university.degree", "professional.course"):
        return "Young Professionals"
    return "Broad Retail"


def _get_segment_map(cur) -> dict[str, int]:
    """Return mapping of segment name -> segment_id."""
    cur.execute("SELECT id, name FROM segments")
    return {r["name"]: r["id"] for r in cur.fetchall()}


def _resolve_segment_id(cur, segment_name: str | None, fallback_row: dict[str, Any] | None = None) -> int:
    """Resolve a segment name to its normalized segment_id."""
    seg_map = _get_segment_map(cur)
    if segment_name and segment_name in seg_map:
        return seg_map[segment_name]
    if fallback_row:
        inferred = _classify_segment(fallback_row)
        if inferred in seg_map:
            return seg_map[inferred]
    return seg_map.get("Broad Retail") or next(iter(seg_map.values()))


def sync_customers_from_csv(force_reload: bool = False, max_per_segment: int = 50) -> tuple[int, bool]:
    """
    Transactionally sync MySQL customers table from CSV.
    Uses DELETE instead of TRUNCATE so inserts stay transactional and FK-safe.
    """
    if not CSV_PATH.exists():
        return 0, False

    current_hash = _file_sha256(CSV_PATH)

    with get_connection() as conn:
        try:
            with conn.cursor(dictionary=True) as cur:
                cur.execute("SELECT csv_hash, row_count FROM dataset_meta WHERE id = 1")
                meta = cur.fetchone()

                if not force_reload and meta and meta["csv_hash"] == current_hash and meta["row_count"] > 0:
                    return int(meta["row_count"]), False

                seg_map = _get_segment_map(cur)
                cur.execute("DELETE FROM customers")

                segment_counts: dict[str, int] = {}
                rows_to_insert: list[tuple[Any, ...]] = []

                with CSV_PATH.open("r", encoding="utf-8") as f:
                    sample = f.read(2048)
                    f.seek(0)
                    delimiter = ";" if sample.count(";") >= sample.count(",") else ","
                    reader = csv.DictReader(f, delimiter=delimiter)

                    for row in reader:
                        seg_name = _classify_segment(row)
                        segment_counts[seg_name] = segment_counts.get(seg_name, 0)
                        if max_per_segment > 0 and segment_counts[seg_name] >= max_per_segment:
                            continue

                        segment_counts[seg_name] += 1
                        lead_idx = sum(segment_counts.values())
                        y_raw = str(row.get("y", "")).strip().lower()
                        actual_outcome = 1 if y_raw == "yes" else (0 if y_raw == "no" else None)
                        rows_to_insert.append(
                            (
                                seg_map[seg_name],
                                row.get("name") or f"Lead #{lead_idx}",
                                row.get("phone") or "",
                                int(row["age"]),
                                row["job"],
                                row["marital"],
                                row["education"],
                                row.get("default", "unknown"),
                                row["housing"],
                                row["loan"],
                                row["contact"],
                                row["month"],
                                row["day_of_week"],
                                int(row["campaign"]),
                                int(row["pdays"]),
                                int(row["previous"]),
                                row["poutcome"],
                                float(row["emp.var.rate"]),
                                float(row["cons.price.idx"]),
                                float(row["cons.conf.idx"]),
                                float(row["euribor3m"]),
                                float(row["nr.employed"]),
                                actual_outcome,
                            )
                        )

                if rows_to_insert:
                    cur.executemany(
                        """
                        INSERT INTO customers (
                            segment_id, name, phone, age, job, marital, education, default_credit,
                            housing, loan, contact, month, day_of_week, campaign,
                            pdays, previous, poutcome, emp_var_rate, cons_price_idx,
                            cons_conf_idx, euribor3m, nr_employed, actual_outcome
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        rows_to_insert,
                    )

                cur.execute(
                    """
                    INSERT INTO dataset_meta (id, csv_hash, row_count)
                    VALUES (1, %s, %s)
                    ON DUPLICATE KEY UPDATE csv_hash = VALUES(csv_hash), row_count = VALUES(row_count)
                    """,
                    (current_hash, len(rows_to_insert)),
                )
            conn.commit()
            return len(rows_to_insert), True
        except Exception:
            conn.rollback()
            raise


def _format_customer_row(r: dict[str, Any]) -> dict[str, Any]:
    """Convert joined MySQL customer row into API-compatible schema."""
    return {
        "id": r["id"],
        "segment": r["segment_name"],
        "segment_id": r["segment_id"],
        "name": r.get("name", f"Lead #{r['id']}"),
        "phone": r.get("phone", ""),
        "age": r["age"],
        "job": r["job"],
        "marital": r["marital"],
        "education": r["education"],
        "default": r["default_credit"],
        "housing": r["housing"],
        "loan": r["loan"],
        "contact": r["contact"],
        "month": r["month"],
        "day_of_week": r["day_of_week"],
        "campaign": r["campaign"],
        "pdays": r["pdays"],
        "previous": r["previous"],
        "poutcome": r["poutcome"],
        "emp.var.rate": r["emp_var_rate"],
        "cons.price.idx": r["cons_price_idx"],
        "cons.conf.idx": r["cons_conf_idx"],
        "euribor3m": r["euribor3m"],
        "nr_employed": r["nr_employed"],
        "actual_outcome": r.get("actual_outcome"),
    }


# ----------------------------------------------------------------------------
# CUSTOMERS CRUD (Create, Read, Update, Delete)
# ----------------------------------------------------------------------------
def fetch_customers(segment: str | None = None, limit: int = 500) -> list[dict[str, Any]]:
    """READ customers joined with normalized segments table."""
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            if segment and segment != "All":
                cur.execute(
                    """
                    SELECT c.*, s.name AS segment_name
                    FROM customers c
                    JOIN segments s ON c.segment_id = s.id
                    WHERE s.name = %s
                    ORDER BY c.id DESC
                    LIMIT %s
                    """,
                    (segment, limit),
                )
            else:
                cur.execute(
                    """
                    SELECT c.*, s.name AS segment_name
                    FROM customers c
                    JOIN segments s ON c.segment_id = s.id
                    ORDER BY c.id DESC
                    LIMIT %s
                    """,
                    (limit,),
                )
            rows = cur.fetchall()
    return [_format_customer_row(r) for r in rows]


def create_customer(data: dict[str, Any], segment_name: str | None = None) -> dict[str, Any]:
    """CREATE a new customer lead in MySQL."""
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            seg_id = _resolve_segment_id(cur, segment_name, fallback_row=data)
            cur.execute(
                """
                INSERT INTO customers (
                    segment_id, name, phone, age, job, marital, education, default_credit,
                    housing, loan, contact, month, day_of_week, campaign,
                    pdays, previous, poutcome, emp_var_rate, cons_price_idx,
                    cons_conf_idx, euribor3m, nr_employed
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    seg_id,
                    data.get("name") or "Customer",
                    data.get("phone") or "",
                    data["age"],
                    data["job"],
                    data["marital"],
                    data["education"],
                    data["default"],
                    data["housing"],
                    data["loan"],
                    data["contact"],
                    data["month"],
                    data["day_of_week"],
                    data["campaign"],
                    data["pdays"],
                    data["previous"],
                    data["poutcome"],
                    data["emp.var.rate"],
                    data["cons.price.idx"],
                    data["cons.conf.idx"],
                    data["euribor3m"],
                    data["nr_employed"],
                ),
            )
            new_id = cur.lastrowid
            cur.execute(
                """
                SELECT c.*, s.name AS segment_name
                FROM customers c
                JOIN segments s ON c.segment_id = s.id
                WHERE c.id = %s
                """,
                (new_id,),
            )
            row = cur.fetchone()
        conn.commit()
    return _format_customer_row(row)


def update_customer(customer_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
    """UPDATE an existing customer lead in MySQL."""
    field_map = {
        "name": "name",
        "phone": "phone",
        "age": "age",
        "job": "job",
        "marital": "marital",
        "education": "education",
        "default": "default_credit",
        "housing": "housing",
        "loan": "loan",
        "contact": "contact",
        "month": "month",
        "day_of_week": "day_of_week",
        "campaign": "campaign",
        "pdays": "pdays",
        "previous": "previous",
        "poutcome": "poutcome",
        "emp.var.rate": "emp_var_rate",
        "cons.price.idx": "cons_price_idx",
        "cons.conf.idx": "cons_conf_idx",
        "euribor3m": "euribor3m",
        "nr_employed": "nr_employed",
    }

    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("SELECT * FROM customers WHERE id = %s", (customer_id,))
            existing = cur.fetchone()
            if not existing:
                return None

            set_clauses: list[str] = []
            params: list[Any] = []

            if "segment" in updates and updates["segment"] is not None:
                seg_id = _resolve_segment_id(cur, updates["segment"])
                set_clauses.append("segment_id = %s")
                params.append(seg_id)
            elif any(k in updates and updates[k] is not None for k in ("age", "job", "education", "poutcome")):
                merged = {
                    "age": updates.get("age") if updates.get("age") is not None else existing["age"],
                    "job": updates.get("job") if updates.get("job") is not None else existing["job"],
                    "education": updates.get("education") if updates.get("education") is not None else existing["education"],
                    "poutcome": updates.get("poutcome") if updates.get("poutcome") is not None else existing["poutcome"],
                }
                seg_id = _resolve_segment_id(cur, None, fallback_row=merged)
                set_clauses.append("segment_id = %s")
                params.append(seg_id)

            for key, col in field_map.items():
                if key in updates and updates[key] is not None:
                    set_clauses.append(f"{col} = %s")
                    params.append(updates[key])

            if set_clauses:
                params.append(customer_id)
                cur.execute(
                    f"UPDATE customers SET {', '.join(set_clauses)} WHERE id = %s",
                    params,
                )

            cur.execute(
                """
                SELECT c.*, s.name AS segment_name
                FROM customers c
                JOIN segments s ON c.segment_id = s.id
                WHERE c.id = %s
                """,
                (customer_id,),
            )
            row = cur.fetchone()
        conn.commit()
    return _format_customer_row(row)


def delete_customer(customer_id: int) -> bool:
    """DELETE a customer lead from MySQL."""
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("DELETE FROM customers WHERE id = %s", (customer_id,))
            deleted = cur.rowcount > 0
        conn.commit()
    return deleted


# ----------------------------------------------------------------------------
# CAMPAIGNS CRUD (Create, Read, Update, Delete)
# ----------------------------------------------------------------------------
def fetch_campaigns() -> list[dict[str, Any]]:
    """READ saved CMO campaign plans joined with segments."""
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(
                """
                SELECT cp.id, cp.name, COALESCE(s.name, 'All') AS segment,
                       cp.tv_radio_spend, cp.meta_spend, cp.google_spend,
                       cp.avg_deposit, cp.cost_per_call, cp.fixed_ops,
                       cp.max_calls, cp.repo_rate, cp.cpi,
                       DATE_FORMAT(cp.updated_at, '%Y-%m-%d %H:%i:%s') AS updated_at
                FROM campaigns cp
                LEFT JOIN segments s ON cp.segment_id = s.id
                ORDER BY cp.id DESC
                """
            )
            return list(cur.fetchall())


def create_campaign(data: dict[str, Any]) -> dict[str, Any]:
    """CREATE a new CMO campaign spend & capacity plan in MySQL."""
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            seg_name = data.get("segment")
            seg_id = _resolve_segment_id(cur, seg_name) if seg_name and seg_name != "All" else None
            cur.execute(
                """
                INSERT INTO campaigns (
                    name, segment_id, tv_radio_spend, meta_spend, google_spend,
                    avg_deposit, cost_per_call, fixed_ops, max_calls, repo_rate, cpi
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    data["name"],
                    seg_id,
                    data["tv_radio_spend"],
                    data["meta_spend"],
                    data["google_spend"],
                    data["avg_deposit"],
                    data["cost_per_call"],
                    data["fixed_ops"],
                    data["max_calls"],
                    data["repo_rate"],
                    data["cpi"],
                ),
            )
            new_id = cur.lastrowid
            cur.execute(
                """
                SELECT cp.id, cp.name, COALESCE(s.name, 'All') AS segment,
                       cp.tv_radio_spend, cp.meta_spend, cp.google_spend,
                       cp.avg_deposit, cp.cost_per_call, cp.fixed_ops,
                       cp.max_calls, cp.repo_rate, cp.cpi,
                       DATE_FORMAT(cp.updated_at, %s) AS updated_at
                FROM campaigns cp
                LEFT JOIN segments s ON cp.segment_id = s.id
                WHERE cp.id = %s
                """,
                ("%Y-%m-%d %H:%i:%s", new_id),
            )
            row = cur.fetchone()
        conn.commit()
    return row


def update_campaign(campaign_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
    """UPDATE an existing CMO campaign spend & capacity plan in MySQL."""
    direct_cols = [
        "name",
        "tv_radio_spend",
        "meta_spend",
        "google_spend",
        "avg_deposit",
        "cost_per_call",
        "fixed_ops",
        "max_calls",
        "repo_rate",
        "cpi",
    ]

    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("SELECT id FROM campaigns WHERE id = %s", (campaign_id,))
            if not cur.fetchone():
                return None

            set_clauses: list[str] = []
            params: list[Any] = []

            if "segment" in updates and updates["segment"] is not None:
                seg_name = updates["segment"]
                seg_id = _resolve_segment_id(cur, seg_name) if seg_name != "All" else None
                set_clauses.append("segment_id = %s")
                params.append(seg_id)

            for col in direct_cols:
                if col in updates and updates[col] is not None:
                    set_clauses.append(f"{col} = %s")
                    params.append(updates[col])

            if set_clauses:
                params.append(campaign_id)
                cur.execute(
                    f"UPDATE campaigns SET {', '.join(set_clauses)} WHERE id = %s",
                    params,
                )

            cur.execute(
                """
                SELECT cp.id, cp.name, COALESCE(s.name, 'All') AS segment,
                       cp.tv_radio_spend, cp.meta_spend, cp.google_spend,
                       cp.avg_deposit, cp.cost_per_call, cp.fixed_ops,
                       cp.max_calls, cp.repo_rate, cp.cpi,
                       DATE_FORMAT(cp.updated_at, %s) AS updated_at
                FROM campaigns cp
                LEFT JOIN segments s ON cp.segment_id = s.id
                WHERE cp.id = %s
                """,
                ("%Y-%m-%d %H:%i:%s", campaign_id),
            )
            row = cur.fetchone()
        conn.commit()
    return row


def delete_campaign(campaign_id: int) -> bool:
    """DELETE a CMO campaign plan from MySQL."""
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("DELETE FROM campaigns WHERE id = %s", (campaign_id,))
            deleted = cur.rowcount > 0
        conn.commit()
    return deleted


# ----------------------------------------------------------------------------
# LOGGING & ANALYTICS
# ----------------------------------------------------------------------------
def log_prediction(
    age: int,
    job: str,
    marital: str,
    contact: str,
    prediction: str,
    probability: float,
    customer_id: int | None = None,
    model_version: str = "Tuned Random Forest",
    input_payload: dict[str, Any] | None = None,
) -> None:
    """Persist a single prediction to MySQL."""
    payload_json = json.dumps(input_payload) if input_payload is not None else None
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(
                """
                INSERT INTO predictions_log (
                    customer_id, age, job, marital, contact, prediction,
                    subscription_probability, model_version, input_payload
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (customer_id, age, job, marital, contact, prediction, probability, model_version, payload_json),
            )
        conn.commit()


def log_predictions_batch(rows: list[tuple[Any, ...]]) -> None:
    """Persist a batch of scored customer predictions to MySQL."""
    if not rows:
        return
    normalized_rows = [
        r if len(r) == 9 else (*r, "Tuned Random Forest", None)
        for r in rows
    ]
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.executemany(
                """
                INSERT INTO predictions_log (
                    customer_id, age, job, marital, contact, prediction,
                    subscription_probability, model_version, input_payload
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                normalized_rows,
            )
        conn.commit()


def get_user_by_api_key(api_key: str) -> dict[str, Any] | None:
    """Look up a user and their RBAC role by API key."""
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(
                "SELECT id, name, role FROM users WHERE api_key = %s",
                (api_key,),
            )
            return cur.fetchone()


def fetch_model_runs() -> list[dict[str, Any]]:
    """Fetch stored model comparison runs from MySQL."""
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(
                """
                SELECT model_name, accuracy, precision_score AS `precision`,
                       recall_score AS recall, f1_score, notes
                FROM model_runs
                ORDER BY f1_score DESC
                """
            )
            return cur.fetchall()


def upsert_model_runs(runs: list[dict[str, Any]]) -> None:
    """Insert or update model comparison runs in MySQL."""
    if not runs:
        return
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.executemany(
                """
                INSERT INTO model_runs (model_name, accuracy, precision_score, recall_score, f1_score, notes)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    accuracy = VALUES(accuracy),
                    precision_score = VALUES(precision_score),
                    recall_score = VALUES(recall_score),
                    f1_score = VALUES(f1_score),
                    notes = VALUES(notes)
                """,
                [
                    (
                        r["model_name"],
                        r["accuracy"],
                        r["precision"],
                        r["recall"],
                        r["f1_score"],
                        r.get("notes", ""),
                    )
                    for r in runs
                ],
            )
        conn.commit()


def log_simulation(
    endpoint: str,
    total_customers: int,
    max_calls: int,
    expected_subscriptions: float,
    random_expected: float | None = None,
    estimated_difference: float | None = None,
    campaign_id: int | None = None,
) -> None:
    """Persist a campaign simulation or strategy comparison run to MySQL."""
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(
                """
                INSERT INTO campaign_simulations (
                    campaign_id, endpoint, total_customers, max_calls,
                    expected_subscriptions, random_expected_subscriptions, estimated_difference
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    campaign_id,
                    endpoint,
                    total_customers,
                    max_calls,
                    expected_subscriptions,
                    random_expected,
                    estimated_difference,
                ),
            )
        conn.commit()


def get_analytics_summary() -> dict[str, Any]:
    """Return MySQL-aggregated analytics across segments, customers, campaigns, and simulations."""
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM customers")
            total_customers = cur.fetchone()["cnt"]

            cur.execute(
                """
                SELECT s.name AS segment, s.senior_bonus_rate, COUNT(c.id) AS count,
                       COALESCE(ROUND(AVG(c.age), 1), 0) AS avg_age
                FROM segments s
                LEFT JOIN customers c ON c.segment_id = s.id
                GROUP BY s.id, s.name, s.senior_bonus_rate
                ORDER BY count DESC
                """
            )
            segment_rows = cur.fetchall()

            cur.execute("SELECT COUNT(*) AS cnt FROM campaigns")
            total_campaigns = cur.fetchone()["cnt"]

            cur.execute(
                """
                SELECT
                    COUNT(*) AS total_predictions,
                    COALESCE(ROUND(AVG(subscription_probability), 2), 0) AS avg_probability,
                    COALESCE(SUM(CASE WHEN prediction = 'Yes' THEN 1 ELSE 0 END), 0) AS yes_count
                FROM predictions_log
                """
            )
            pred_stats = cur.fetchone()

            cur.execute(
                """
                SELECT
                    COUNT(*) AS total_simulations,
                    COALESCE(ROUND(AVG(expected_subscriptions), 2), 0) AS avg_expected_subs,
                    COALESCE(ROUND(AVG(estimated_difference), 2), 0) AS avg_ai_lift
                FROM campaign_simulations
                """
            )
            sim_stats = cur.fetchone()

            cur.execute(
                """
                SELECT id, DATE_FORMAT(created_at, '%Y-%m-%d %H:%i:%s') AS created_at,
                       endpoint, total_customers, max_calls,
                       expected_subscriptions, random_expected_subscriptions, estimated_difference
                FROM campaign_simulations
                ORDER BY id DESC
                LIMIT 10
                """
            )
            recent_sims = cur.fetchall()

    return {
        "database_engine": "MySQL (3NF Relational)",
        "total_customers_in_db": total_customers,
        "total_saved_campaigns": total_campaigns,
        "segments": list(segment_rows),
        "predictions": {
            "total": pred_stats["total_predictions"],
            "avg_probability": float(pred_stats["avg_probability"]),
            "yes_count": int(pred_stats["yes_count"]),
        },
        "simulations": {
            "total": sim_stats["total_simulations"],
            "avg_expected_subscriptions": float(sim_stats["avg_expected_subs"]),
            "avg_ai_lift": float(sim_stats["avg_ai_lift"]),
        },
        "recent_simulations": list(recent_sims),
    }
