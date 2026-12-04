import json
import logging
import os
import threading
from pathlib import Path
from typing import Literal, Optional

import joblib
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import database
import trainer

logger = logging.getLogger("campaignpilot")

# --------------------------------
# 1. Create FastAPI application
# --------------------------------

app = FastAPI(title="CampaignPilot")

_default_origins = [
    "https://bankcampaign.onrender.com",
    "http://127.0.0.1:8000",
    "http://localhost:8000",
]
_extra_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_default_origins + _extra_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "bankreach_random_forest_model.joblib"
MODEL_COMPARISON_PATH = BASE_DIR / "model_comparison.json"
_model_lock = threading.RLock()
_db_startup_error: Optional[str] = None

try:
    database.init_db()
except Exception as exc:
    _db_startup_error = str(exc)

if not MODEL_PATH.exists():
    raise RuntimeError(f"Saved model artifact not found at {MODEL_PATH}")

artifact = joblib.load(MODEL_PATH)
model = artifact["model"]
feature_columns = artifact["feature_columns"]

# Seed model_comparison runs into MySQL if available
if MODEL_COMPARISON_PATH.exists():
    try:
        _comp_runs = json.loads(MODEL_COMPARISON_PATH.read_text(encoding="utf-8"))
        database.upsert_model_runs(_comp_runs)
    except Exception:
        pass


# --------------------------------
# 2. Pydantic Schemas with Validation
# --------------------------------

JobType = Literal[
    "admin.",
    "blue-collar",
    "entrepreneur",
    "housemaid",
    "management",
    "retired",
    "self-employed",
    "services",
    "student",
    "technician",
    "unemployed",
    "unknown",
]
MaritalType = Literal["divorced", "married", "single", "unknown"]
EducationType = Literal[
    "basic.4y",
    "basic.6y",
    "basic.9y",
    "high.school",
    "illiterate",
    "professional.course",
    "university.degree",
    "unknown",
]
BinaryUnknownType = Literal["no", "yes", "unknown"]
ContactType = Literal["cellular", "telephone"]
MonthType = Literal["mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
DayOfWeekType = Literal["mon", "tue", "wed", "thu", "fri"]
PoutcomeType = Literal["failure", "nonexistent", "success"]


class Customer(BaseModel):
    id: Optional[int] = None
    name: Optional[str] = Field(default=None, max_length=120)
    phone: Optional[str] = Field(default="", max_length=24)
    age: int = Field(ge=17, le=120)
    job: JobType
    marital: MaritalType
    education: EducationType
    default: BinaryUnknownType
    housing: BinaryUnknownType
    loan: BinaryUnknownType
    contact: ContactType
    month: MonthType
    day_of_week: DayOfWeekType
    campaign: int = Field(ge=1)
    pdays: int = Field(ge=0)
    previous: int = Field(ge=0)
    poutcome: PoutcomeType

    emp_var_rate: float = Field(alias="emp.var.rate")
    cons_price_idx: float = Field(alias="cons.price.idx")
    cons_conf_idx: float = Field(alias="cons.conf.idx")
    euribor3m: float = Field(ge=0)
    nr_employed: float = Field(gt=0)

    model_config = {"populate_by_name": True}


class CustomerCreate(Customer):
    name: str = Field(min_length=1, max_length=120)
    phone: str = Field(default="", max_length=24)
    segment: Optional[str] = None


class CustomerUpdate(BaseModel):
    segment: Optional[str] = None
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=24)
    age: Optional[int] = Field(default=None, ge=17, le=120)
    job: Optional[JobType] = None
    marital: Optional[MaritalType] = None
    education: Optional[EducationType] = None
    default: Optional[BinaryUnknownType] = None
    housing: Optional[BinaryUnknownType] = None
    loan: Optional[BinaryUnknownType] = None
    contact: Optional[ContactType] = None
    month: Optional[MonthType] = None
    day_of_week: Optional[DayOfWeekType] = None
    campaign: Optional[int] = Field(default=None, ge=1)
    pdays: Optional[int] = Field(default=None, ge=0)
    previous: Optional[int] = Field(default=None, ge=0)
    poutcome: Optional[PoutcomeType] = None
    emp_var_rate: Optional[float] = Field(default=None, alias="emp.var.rate")
    cons_price_idx: Optional[float] = Field(default=None, alias="cons.price.idx")
    cons_conf_idx: Optional[float] = Field(default=None, alias="cons.conf.idx")
    euribor3m: Optional[float] = Field(default=None, ge=0)
    nr_employed: Optional[float] = Field(default=None, gt=0)

    model_config = {"populate_by_name": True}


class CustomerBatch(BaseModel):
    customers: list[Customer] = Field(min_length=1)


class CampaignRequest(BaseModel):
    customers: list[Customer] = Field(min_length=1)
    max_calls: int = Field(gt=0)
    campaign_id: Optional[int] = None
    log_run: bool = True


class StrategyComparisonRequest(BaseModel):
    customers: list[Customer] = Field(min_length=1)
    max_calls: int = Field(gt=0)
    campaign_id: Optional[int] = None


class CampaignPlanCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    segment: str = "All"
    tv_radio_spend: float = Field(ge=0, default=150000)
    meta_spend: float = Field(ge=0, default=95000)
    google_spend: float = Field(ge=0, default=120000)
    avg_deposit: float = Field(gt=0, default=250000)
    cost_per_call: float = Field(gt=0, default=350)
    fixed_ops: float = Field(ge=0, default=25000)
    max_calls: int = Field(gt=0, default=30)
    repo_rate: float = Field(ge=0, le=20, default=5.50)
    cpi: float = Field(gt=0, default=93.994)


class CampaignPlanUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    segment: Optional[str] = None
    tv_radio_spend: Optional[float] = Field(default=None, ge=0)
    meta_spend: Optional[float] = Field(default=None, ge=0)
    google_spend: Optional[float] = Field(default=None, ge=0)
    avg_deposit: Optional[float] = Field(default=None, gt=0)
    cost_per_call: Optional[float] = Field(default=None, gt=0)
    fixed_ops: Optional[float] = Field(default=None, ge=0)
    max_calls: Optional[int] = Field(default=None, gt=0)
    repo_rate: Optional[float] = Field(default=None, ge=0, le=20)
    cpi: Optional[float] = Field(default=None, gt=0)


# --------------------------------
# 3. Shared Model Scoring Helper (Thread-safe & DRY)
# --------------------------------

def _safe_db_log(fn, *args, **kwargs) -> None:
    """Run non-critical database audit logging without failing API responses."""
    try:
        fn(*args, **kwargs)
    except Exception as exc:
        logger.warning("Database logging skipped (%s): %s", getattr(fn, "__name__", repr(fn)), exc)


def _score_customers(records: list[dict]) -> tuple[list[int], list[float]]:
    """Encode customer dicts and return (predictions, yes_probabilities_pct)."""
    input_df = pd.DataFrame(records)
    if "nr_employed" in input_df.columns and "nr.employed" not in input_df.columns:
        input_df = input_df.rename(columns={"nr_employed": "nr.employed"})
    drop_cols = [c for c in ("id", "name", "phone", "segment", "actual_outcome") if c in input_df.columns]
    if drop_cols:
        input_df = input_df.drop(columns=drop_cols)
    input_encoded = pd.get_dummies(input_df)

    with _model_lock:
        aligned = input_encoded.reindex(columns=feature_columns, fill_value=0)
        preds = [int(p) for p in model.predict(aligned)]
        proba = model.predict_proba(aligned)
        yes_index = list(model.classes_).index(1)

    probs_pct = [round(float(row[yes_index] * 100), 2) for row in proba]
    return preds, probs_pct


def _apply_retrained_artifact() -> dict:
    """Retrain the RandomForest model on database.CSV_PATH and swap active globals."""
    global artifact, model, feature_columns
    new_artifact = trainer.train_model_from_csv(database.CSV_PATH)
    with _model_lock:
        artifact = new_artifact
        model = new_artifact["model"]
        feature_columns = new_artifact["feature_columns"]
    return new_artifact["metrics"]


# --------------------------------
# 4. Home, Health & Static Frontend
# --------------------------------

@app.get("/")
def home():
    return {"message": "Welcome to CampaignPilot"}


@app.get("/health")
def health_check():
    db_ok, db_msg = database.check_db_health()
    with _model_lock:
        loaded_features = len(feature_columns)
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else db_msg,
        "startup_error": _db_startup_error,
        "model_features": loaded_features,
    }


@app.get("/app")
def serve_frontend():
    return FileResponse(
        BASE_DIR / "index.html",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


@app.get("/style.css")
def serve_css():
    return FileResponse(
        BASE_DIR / "style.css",
        media_type="text/css",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


@app.get("/script.js")
def serve_js():
    return FileResponse(
        BASE_DIR / "script.js",
        media_type="application/javascript",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


# --------------------------------
# 5. ML Prediction & Campaign Endpoints
# --------------------------------

@app.post("/predict")
def predict_customer(customer: Customer):
    customer_data = customer.model_dump(by_alias=True)
    preds, probs = _score_customers([customer_data])
    pred_label = "Yes" if preds[0] == 1 else "No"
    prob = probs[0]

    _safe_db_log(
        database.log_prediction,
        age=customer.age,
        job=customer.job,
        marital=customer.marital,
        contact=customer.contact,
        prediction=pred_label,
        probability=prob,
        customer_id=customer.id,
        model_version=artifact.get("model_name", "Tuned Random Forest"),
        input_payload=customer_data,
    )

    return {
        "prediction": pred_label,
        "subscription_probability": prob,
    }


@app.post("/prioritize")
def prioritize_customers(batch: CustomerBatch):
    records = [c.model_dump(by_alias=True) for c in batch.customers]
    _, probs = _score_customers(records)

    results = [
        {"customer_number": i + 1, "subscription_probability": prob}
        for i, prob in enumerate(probs)
    ]
    results.sort(key=lambda x: x["subscription_probability"], reverse=True)
    for rank, item in enumerate(results, start=1):
        item["priority_rank"] = rank

    return {"prioritized_customers": results}


@app.get("/model-info")
def model_info():
    with _model_lock:
        return {
            "project_name": "CampaignPilot",
            "model_name": artifact.get("model_name", "Random Forest"),
            "model_type": type(model).__name__,
            "number_of_features": len(feature_columns),
            "excluded_features": artifact.get("excluded_features", []),
            "target_mapping": artifact.get("target_mapping", {}),
        }


@app.get("/model-metrics")
def model_metrics():
    with _model_lock:
        metrics = artifact.get("metrics")
    if not metrics:
        raise HTTPException(status_code=503, detail="Model metrics metadata not available.")
    return metrics


@app.post("/campaign-simulator")
def campaign_simulator(request: CampaignRequest):
    total_customers = len(request.customers)
    if request.max_calls > total_customers:
        raise HTTPException(
            status_code=400,
            detail=f"Call capacity ({request.max_calls}) cannot exceed total customers ({total_customers}).",
        )

    records = [c.model_dump(by_alias=True) for c in request.customers]
    _, probs = _score_customers(records)

    results = [
        {"customer_number": i + 1, "subscription_probability": prob}
        for i, prob in enumerate(probs)
    ]
    results.sort(key=lambda x: x["subscription_probability"], reverse=True)

    selected_customers = results[: request.max_calls]
    expected_subscriptions = round(
        sum(c["subscription_probability"] / 100 for c in selected_customers), 2
    )

    if request.log_run:
        _safe_db_log(
            database.log_simulation,
            endpoint="/campaign-simulator",
            total_customers=total_customers,
            max_calls=request.max_calls,
            expected_subscriptions=expected_subscriptions,
            campaign_id=request.campaign_id,
        )

    return {
        "total_customers": total_customers,
        "available_call_capacity": request.max_calls,
        "customers_selected": len(selected_customers),
        "expected_subscriptions": expected_subscriptions,
        "selected_customers": selected_customers,
    }


@app.post("/compare-strategies")
def compare_strategies(request: StrategyComparisonRequest):
    total_customers = len(request.customers)
    if request.max_calls > total_customers:
        raise HTTPException(
            status_code=400,
            detail=f"Call capacity ({request.max_calls}) cannot exceed total customers ({total_customers}).",
        )

    records = [c.model_dump(by_alias=True) for c in request.customers]
    preds, probs = _score_customers(records)

    results = [
        {"customer_number": i + 1, "subscription_probability": prob}
        for i, prob in enumerate(probs)
    ]

    ai_selected = sorted(
        results, key=lambda x: x["subscription_probability"], reverse=True
    )[: request.max_calls]

    # Log top 5 prioritized customer predictions to predictions_log with customer_id FK
    top_pred_rows = []
    model_ver = artifact.get("model_name", "Tuned Random Forest")
    for item in ai_selected[:5]:
        idx = item["customer_number"] - 1
        cust = request.customers[idx]
        pred_label = "Yes" if preds[idx] == 1 else "No"
        top_pred_rows.append(
            (
                cust.id,
                cust.age,
                cust.job,
                cust.marital,
                cust.contact,
                pred_label,
                item["subscription_probability"],
                model_ver,
                json.dumps(cust.model_dump(by_alias=True)),
            )
        )
    _safe_db_log(database.log_predictions_batch, top_pred_rows)

    random_selected = (
        pd.DataFrame(results)
        .sample(n=request.max_calls)
        .to_dict(orient="records")
    )

    ai_expected = round(sum(x["subscription_probability"] / 100 for x in ai_selected), 2)
    avg_prob = sum(x["subscription_probability"] for x in results) / total_customers
    random_expected = round((avg_prob / 100) * request.max_calls, 2)
    diff_rounded = round(ai_expected - random_expected, 2)

    _safe_db_log(
        database.log_simulation,
        endpoint="/compare-strategies",
        total_customers=total_customers,
        max_calls=request.max_calls,
        expected_subscriptions=ai_expected,
        random_expected=random_expected,
        estimated_difference=diff_rounded,
        campaign_id=request.campaign_id,
    )

    return {
        "total_customers": total_customers,
        "calling_capacity": request.max_calls,
        "AI_strategy": {
            "customers_selected": len(ai_selected),
            "expected_subscriptions": ai_expected,
            "selected_customers": ai_selected,
        },
        "Random_strategy": {
            "customers_selected": len(random_selected),
            "expected_subscriptions": random_expected,
            "selected_customers": random_selected,
        },
        "estimated_difference": diff_rounded,
    }


# --------------------------------
# 6. MySQL CRUD Endpoints: Customers
# --------------------------------

@app.get("/customers")
def get_customers(segment: str = "All", limit: int = 500):
    customers = database.fetch_customers(segment=segment, limit=limit)
    return {
        "segment": segment,
        "count": len(customers),
        "customers": customers,
    }


@app.post("/customers", status_code=201)
def create_customer_lead(customer: CustomerCreate):
    data = customer.model_dump(by_alias=True)
    seg = data.pop("segment", None)
    created = database.create_customer(data, segment_name=seg)
    return {"status": "created", "customer": created}


@app.put("/customers/{customer_id}")
def update_customer_lead(customer_id: int, updates: CustomerUpdate):
    payload = updates.model_dump(by_alias=True, exclude_unset=True)
    updated = database.update_customer(customer_id, payload)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found.")
    return {"status": "updated", "customer": updated}


@app.delete("/customers/{customer_id}")
def delete_customer_lead(customer_id: int):
    deleted = database.delete_customer(customer_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found.")
    return {"status": "deleted", "customer_id": customer_id}


# --------------------------------
# 7. MySQL CRUD Endpoints: Campaigns & Spend Plans
# --------------------------------

@app.get("/campaigns")
def list_campaigns():
    return {"campaigns": database.fetch_campaigns()}


@app.post("/campaigns", status_code=201)
def create_campaign_plan(plan: CampaignPlanCreate):
    created = database.create_campaign(plan.model_dump())
    return {"status": "created", "campaign": created}


@app.put("/campaigns/{campaign_id}")
def update_campaign_plan(campaign_id: int, updates: CampaignPlanUpdate):
    payload = updates.model_dump(exclude_unset=True)
    updated = database.update_campaign(campaign_id, payload)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Campaign {campaign_id} not found.")
    return {"status": "updated", "campaign": updated}


@app.delete("/campaigns/{campaign_id}")
def delete_campaign_plan(campaign_id: int):
    deleted = database.delete_campaign(campaign_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Campaign {campaign_id} not found.")
    return {"status": "deleted", "campaign_id": campaign_id}


# --------------------------------
# 8. Analytics & Dataset Management
# --------------------------------

@app.get("/analytics/summary")
def analytics_summary():
    return database.get_analytics_summary()


@app.get("/model-comparison")
def model_comparison():
    try:
        db_runs = database.fetch_model_runs()
        if db_runs:
            return {"models": db_runs, "source": "mysql"}
    except Exception:
        pass
    if MODEL_COMPARISON_PATH.exists():
        return {"models": json.loads(MODEL_COMPARISON_PATH.read_text(encoding="utf-8")), "source": "json"}
    return {"models": [], "source": "none"}


@app.get("/validation/lift-curve")
def validation_lift_curve(segment: str = "All", limit: int = 500):
    all_db_rows: list[dict] = []
    try:
        all_db_rows = database.fetch_customers(segment=segment, limit=limit)
    except Exception:
        all_db_rows = []

    rows = [c for c in all_db_rows if c.get("actual_outcome") in (0, 1)]
    outcome_source = "actual"

    if not rows and database.CSV_PATH.exists():
        delim = trainer._detect_delimiter(database.CSV_PATH)
        df = pd.read_csv(database.CSV_PATH, sep=delim).tail(limit)
        if "y" in df.columns:
            for rec in df.to_dict(orient="records"):
                y_val = 1 if str(rec.get("y", "")).strip().lower() in ("yes", "1") else 0
                rec["actual_outcome"] = y_val
                rows.append(rec)

    if not rows and all_db_rows:
        rows = all_db_rows
        outcome_source = "estimated"

    if not rows:
        return {"total_evaluated": 0, "total_positives": 0, "outcome_source": "none", "curve": []}

    _, probs = _score_customers(rows)
    if outcome_source == "actual":
        outcomes = [float(int(r["actual_outcome"])) for r in rows]
    else:
        outcomes = [float(p) / 100.0 for p in probs]

    paired = sorted(zip(probs, outcomes), key=lambda x: x[0], reverse=True)
    total_n = len(paired)
    total_pos = sum(y for _, y in paired)

    curve = []
    for share in (10, 20, 30, 40, 50, 60, 70, 80, 90, 100):
        k = max(1, round(total_n * (share / 100)))
        top_k = paired[:k]
        hits = sum(y for _, y in top_k)
        curve.append(
            {
                "share_pct": share,
                "customers_contacted": k,
                "actual_subscribers": round(hits, 2),
                "response_rate_pct": round((hits / k) * 100, 2),
                "model_capture_pct": round((hits / total_pos) * 100, 1) if total_pos > 0 else 0.0,
                "random_capture_pct": float(share),
            }
        )

    return {
        "total_evaluated": total_n,
        "total_positives": round(total_pos, 2),
        "baseline_rate_pct": round((total_pos / total_n) * 100, 2),
        "outcome_source": outcome_source,
        "curve": curve,
    }


@app.post("/dataset/reload")
def reload_dataset():
    row_count, _ = database.sync_customers_from_csv(force_reload=True)
    metrics = _apply_retrained_artifact()
    return {
        "status": "reloaded_and_trained",
        "rows_loaded": row_count,
        "metrics": metrics,
    }


@app.post("/dataset/upload")
async def upload_dataset(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file.")

    content = await file.read()
    if not content.strip():
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")

    staging_path = BASE_DIR / "_staging_upload.csv"
    staging_path.write_bytes(content)

    try:
        new_artifact = trainer.train_model_from_csv(staging_path)
    except Exception as exc:
        staging_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Invalid dataset format: {exc}")

    staging_path.replace(database.CSV_PATH)
    row_count, _ = database.sync_customers_from_csv(force_reload=True)

    global artifact, model, feature_columns
    with _model_lock:
        artifact = new_artifact
        model = new_artifact["model"]
        feature_columns = new_artifact["feature_columns"]

    return {
        "status": "uploaded_and_trained",
        "filename": file.filename,
        "rows_loaded": row_count,
        "metrics": new_artifact["metrics"],
    }


# --------------------------------
# 9. Live India RBI Repo Rate Endpoint
# --------------------------------

_rbi_cache: dict = {"rate": 5.50, "source": "fallback", "fetched_at": 0.0}


@app.get("/macro/rbi-rate")
def get_live_rbi_rate():
    import re
    import time
    import urllib.request

    now = time.time()
    if now - _rbi_cache["fetched_at"] < 3600 and _rbi_cache["fetched_at"] > 0:
        return {
            "repo_rate": _rbi_cache["rate"],
            "source": _rbi_cache["source"],
        }

    try:
        req = urllib.request.Request(
            "https://www.rbi.org.in/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=3) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        match = re.search(r"Policy\s+Repo\s+Rate[^0-9]*([0-9]+\.[0-9]+)\s*%", html, re.IGNORECASE)
        if match:
            rate = float(match.group(1))
            _rbi_cache.update({"rate": rate, "source": "live-rbi", "fetched_at": now})
            return {"repo_rate": rate, "source": "live-rbi"}
    except Exception:
        pass

    _rbi_cache.update({"rate": 5.50, "source": "fallback", "fetched_at": now})
    return {"repo_rate": 5.50, "source": "fallback"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
