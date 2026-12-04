# CampaignPilot — Banking Campaign Response & ROI Platform

**Live Application:** https://bankcampaign.onrender.com/app  
**API Docs (Swagger):** https://bankcampaign.onrender.com/docs

CampaignPilot is a FastAPI + MySQL + Vanilla JS decision-support dashboard for bank term-deposit campaigns, powered by a Tuned Random Forest classifier trained on the UCI Bank Marketing dataset.

---

## Architecture

```mermaid
flowchart LR
    UI["Vanilla JS Dashboard (/app)"] -->|REST + X-API-Key| API["FastAPI Backend (main.py)"]
    API -->|Scoring| ML["Tuned Random Forest (.joblib)"]
    API -->|CRUD & Audit Logs| DB["MySQL 8+ (database.py)"]
    API -->|Live Repo Rate| RBI["RBI Policy Repo Rate"]
```

---

## Entity-Relationship Diagram (MySQL Schema)

```mermaid
erDiagram
    segments ||--o{ customers : "has"
    segments ||--o{ campaigns : "targets"
    campaigns ||--o{ campaign_simulations : "logs"
    customers ||--o{ predictions_log : "scored_in"

    segments {
        int id PK
        varchar name UK
        varchar description
    }
    customers {
        int id PK
        int segment_id FK
        varchar name
        varchar phone
        int age
        varchar job
        varchar contact
        varchar poutcome
        double nr_employed
        tinyint actual_outcome
    }
    campaigns {
        int id PK
        varchar name
        int segment_id FK
        double tv_radio_spend
        double meta_spend
        double google_spend
        double avg_deposit
        double cost_per_call
        double fixed_ops
        int max_calls
        double repo_rate
        double cpi
    }
    campaign_simulations {
        int id PK
        int campaign_id FK
        varchar endpoint
        int total_customers
        int max_calls
        double expected_subscriptions
        double random_expected_subscriptions
        double estimated_difference
        timestamp created_at
    }
    predictions_log {
        int id PK
        int customer_id FK
        varchar prediction
        double subscription_probability
        varchar model_version
        longtext input_payload
        timestamp created_at
    }
    users {
        int id PK
        varchar name
        enum role
        varchar api_key UK
    }
```

---

## Local Setup

1. **Dataset:** Download `bank-additional-full.csv` from the [UCI Bank Marketing Dataset](https://archive.ics.uci.edu/dataset/222/bank+marketing) and place it in the project root.
2. **Install dependencies:**
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. **Configure MySQL environment variables:**
   ```bash
   export MYSQL_HOST=127.0.0.1
   export MYSQL_PORT=3306
   export MYSQL_USER=root
   export MYSQL_PASSWORD=your_mysql_password
   export MYSQL_DB=bank_campaign_db
   ```
4. **Run the server:**
   ```bash
   uvicorn main:app --reload --port 8000
   ```
5. **Open the dashboard:** http://127.0.0.1:8000/app

---

## Role-Based API Access (`X-API-Key`)

| Role | Default Demo Key | Permissions |
| --- | --- | --- |
| `analyst` | `cp-analyst-key` | Read endpoints, `/predict`, `/prioritize`, `/campaign-simulator`, `/compare-strategies` |
| `campaign_manager` | `cp-manager-key` | Analyst + CRUD on `/customers` and `/campaigns` |
| `admin` | `cp-admin-key` | Full access including `/dataset/reload` and `/dataset/upload` |

---

## Running Tests

```bash
pip install -r requirements-dev.txt
./venv/bin/python -m unittest discover -s tests -v
```

### Sample `/predict` Payload
```json
{
  "age": 35,
  "job": "technician",
  "marital": "married",
  "education": "university.degree",
  "default": "no",
  "housing": "yes",
  "loan": "no",
  "contact": "cellular",
  "month": "may",
  "day_of_week": "mon",
  "campaign": 2,
  "pdays": 999,
  "previous": 0,
  "poutcome": "nonexistent",
  "emp.var.rate": 1.1,
  "cons.price.idx": 93.994,
  "cons.conf.idx": -36.4,
  "euribor3m": 4.857,
  "nr_employed": 5191.0
}
```
