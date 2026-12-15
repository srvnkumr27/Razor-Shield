# RazorShield: AI Risk Manager

Defense-only transaction fraud-risk screening for merchant loss prevention.

RazorShield is a working prototype built for the **AI Risk Manager** track of a hackathon. It scores a transaction, lists the model signals that raised the score, and returns one defensive action: **APPROVE**, **VERIFY** or **REVIEW**.

> **Scope:** The project detects one class of loss, transaction fraud. It does not generate attack instructions, exploit payment systems or automate offensive activity.

**Status:** Hackathon prototype. It is not a payment-gateway model and must not be used to decline customers automatically.

## What is in the project

| Part | Location | What it does |
|---|---|---|
| Model training | `train_model.py` | Trains a LightGBM classifier on the IEEE-CIS Fraud Detection data and writes the model and metrics. |
| Model and metrics | `artifacts/` | `fraud_model.joblib` (trained model) and `metrics.json` (recorded evaluation). |
| API | `backend/app.py` | FastAPI service with `/health`, `/metrics` and `/risk`. |
| Dashboard | `frontend/` | React and Vite page that sends a transaction to the API and shows the result. |
| Smoke test | `tests/smoke_test.py` | Calls the running API and checks the response shape. |
| Model card | `MODEL_CARD.md` | Model, data split, intended use and limitations. |

## Evaluation snapshot

`artifacts/metrics.json` is the recorded output of `train_model.py`. The split is chronological by `TransactionDT`: 70% train (413,378 rows), 15% validation (88,581) and 15% held-out test (88,581).

| Metric | Validation | Held-out test |
|---|---:|---:|
| PR-AUC | 0.1254 | **0.1271** |
| ROC-AUC | 0.7505 | **0.7473** |
| Precision @ 0.07 | 17.12% | **17.61%** |
| Recall @ 0.07 | 38.40% | **41.49%** |
| F1 @ 0.07 | 23.68% | **24.72%** |
| False-positive rate | 6.61% | **7.00%** |
| TP | 1,168 | **1,279** |
| FP | 5,655 | **5,985** |
| TN | 79,884 | **79,513** |
| FN | 1,874 | **1,804** |
| Error cost units | 24,395 | **24,025** |

### How to read these numbers

- Fraud is rare in this data. In the test split, 3,083 of 88,581 transactions are fraud (3.5%).
- A random scorer would get a PR-AUC of about 0.035. The model's 0.127 is about 3.7 times that.
- At the chosen threshold, 17.6% of flagged transactions are fraud, about 5 times the base rate. The model catches 41.5% of fraud and flags 8.2% of all transactions.
- Most flags are false alarms (5,985 false positives against 1,279 true positives). The model is suited to prioritising human review, not to blocking transactions.

### Threshold and cost model

The threshold **0.07** was chosen on the validation set only, by minimising `10 x FN + 1 x FP`.

- A missed fraud (false negative) costs 10 units.
- A flagged legitimate transaction (false positive) costs 1 unit.

These units are illustrative. They are **not** merchant rupees. A real deployment needs calibrated costs that include fraud loss, review cost, customer friction and recovery rates.

The validation set was also used for early stopping while training the model. The held-out test set was used only for the final report.

## How a decision is made

The API turns the fraud probability `p` into a risk level and an action:

| Probability | Risk level | Action |
|---|---|---|
| `p` below 0.03 | LOW | APPROVE |
| 0.03 to below 0.07 | MEDIUM | VERIFY |
| 0.07 or above | HIGH | REVIEW |

The 0.07 boundary is the validation-selected threshold. The lower boundary is set in `backend/app.py` as `min(0.03, threshold x 0.5)` and was not tuned on validation data.

The response also contains `reasons` (up to four features that pushed the score up) and `contextual_alerts`. A billing and shipping location mismatch appears as an alert only. It is **not** part of the model score.

## API

Start the backend (see [Run locally](#run-locally)), then call:

| Endpoint | Method | Returns |
|---|---|---|
| `/health` | GET | Status, model name and threshold. |
| `/metrics` | GET | The contents of `artifacts/metrics.json`. |
| `/risk` | POST | Risk score, probability, level, action, reasons and alerts. |

Example request body for `/risk`:

```json
{
  "transaction_id": "DEMO-TXN-001",
  "amount": 2500,
  "transaction_date": "2026-08-30",
  "transaction_time": "14:30",
  "product_type": "W",
  "payment_network": "visa",
  "card_type": "debit",
  "email_domain": "gmail.com",
  "device_type": "desktop",
  "billing_location": "Hyderabad",
  "shipping_location": "Hyderabad"
}
```

`product_type` is an IEEE-CIS `ProductCD` code. The dashboard shows friendly labels such as "Electronics" and maps them to these codes. Several labels share one code, so the labels are demo names, not the dataset's merchant categories.

## Features

The model uses 11 compact features that a dashboard form can supply:

`TransactionAmt`, `tx_hour`, `tx_day_of_week`, `amt_log1p`, `missing_count`, `ProductCD`, `card4` (payment network), `card6` (card type), `P_emaildomain`, `R_emaildomain` and `DeviceType`.

No card number, CVV, password or payment instrument identifier is requested or used.

## Known limitations

These come from reading `train_model.py` and `backend/app.py`.

1. **Time features are not aligned between training and serving.** In the IEEE-CIS data, `TransactionDT` is an offset from an undisclosed start time. Training derives hour and day of week from that offset. The API derives them from the real calendar date and time you enter.
2. **`missing_count` is always 0 in the API.** Training computes it from the missing fields in each record. The API sets it to 0 for every request.
3. **One email domain fills two features.** The dashboard has a single email field, and the API uses it for both the purchaser and the recipient domain.
4. **Weak absolute performance.** A PR-AUC of 0.127 and 17.6% precision mean the model produces many false alarms. The feature set leaves out velocity, customer history and device relationships that production systems rely on.
5. **Single run.** The metrics come from one training run with seed 42. There are no confidence intervals and no cross-validation.
6. **Local demo security.** The API allows requests from any origin and has no authentication. The dashboard calls `http://localhost:8000`. The model file is loaded with `joblib`, which can run code, so load only model files you trust.
7. **Limited tests.** The only test is an API smoke test. It checks the response format, not model quality.

## Dataset

Training uses the IEEE-CIS Fraud Detection data (Kaggle competition `ieee-fraud-detection`). The raw files are **not included** in this repository. Check the dataset's terms before you download or reuse it.

Place the files here before retraining:

```text
data_raw/train_transaction.csv
data_raw/train_identity.csv
```

`data_raw/` is listed in `.gitignore`.

## Project structure

```text
Razor-Shield/
├── artifacts/
│   ├── fraud_model.joblib
│   └── metrics.json
├── backend/
│   ├── __init__.py
│   ├── app.py
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   └── src/
│       ├── main.jsx
│       └── styles.css
├── tests/
│   ├── README.md
│   └── smoke_test.py
├── .gitignore
├── LICENSE
├── MODEL_CARD.md
├── README.md
├── run_backend.bat
├── run_frontend.bat
└── train_model.py
```

## Run locally

Python and Node.js versions are not pinned. Backend dependencies are listed in `backend/requirements.txt`.

### 1. Backend

```bash
cd backend
python -m pip install -r requirements.txt
uvicorn app:app --reload --port 8000
```

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local Vite URL shown in the terminal. On Windows, `run_backend.bat` and `run_frontend.bat` run the same steps.

### 3. Smoke test

With the backend running, from the project root:

```bash
python tests/smoke_test.py
```

The test checks `/health` and `/metrics`, sends one `/risk` request and checks that the action, risk level and probability are valid. A passing run prints `RazorShield smoke test: PASS`.

## Retrain

After placing the two CSV files under `data_raw/`:

```bash
python train_model.py
```

The script regenerates `artifacts/fraud_model.joblib` and `artifacts/metrics.json`. Retraining may produce slightly different numbers from the table above.

## Defense-only design and responsible use

RazorShield provides risk detection and decision support only. It does not provide methods to bypass fraud controls, create fraudulent transactions, evade detection or attack financial systems.

Do not deploy it to decline customers automatically. A real deployment needs validation on merchant data, human oversight, fairness review, drift monitoring, security controls and merchant-specific cost calibration.

## License

MIT. See [LICENSE](LICENSE). The license covers this repository's code. It does not cover the IEEE-CIS dataset.
