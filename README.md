# RazorShield — AI Risk Manager

**Defense-only transaction fraud-risk screening for merchant loss prevention.**

RazorShield is a compact, working fraud detector designed for the **AI Risk Manager** track. It scores a transaction, explains the strongest model signals, and returns a defensive action: **APPROVE, VERIFY, or REVIEW**.

> **Scope:** This prototype detects one class of loss—transaction fraud. It does not generate attack instructions, exploit payment systems, or automate offensive activity.

## Why it fits the track

- Working fraud-risk detector using LightGBM
- Chronological **70% train / 15% validation / 15% held-out test** split
- Threshold selected **only on validation** using an explicit illustrative cost model
- Held-out test **precision, recall, F1, PR-AUC, ROC-AUC, confusion matrix and false-positive rate** reported
- False-positive and false-negative costs shown as separate, auditable quantities
- FastAPI `/risk`, `/health`, and `/metrics` endpoints
- React/Vite dashboard for live demonstration
- Model contribution explanations for the top positive risk signals
- No real card number, CVV, password, or payment instrument identifier is requested

## Evaluation snapshot

The included `artifacts/metrics.json` is the recorded evaluation artifact from the chronological split.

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

### Cost model

For threshold selection only, RazorShield uses an intentionally simple illustrative loss model:

- **False negative (missed fraud): 10 cost units**
- **False positive (legitimate transaction flagged): 1 cost unit**
- Total error cost = `10 × FN + 1 × FP`

The threshold **0.07 was selected on the validation set only**. The held-out test set was not used to choose the threshold.

These cost units are **not claimed to be real merchant rupees**. A production deployment must replace them with calibrated merchant loss estimates, including fraud loss, review cost, customer-friction cost and recovery rates.

## Feature scope and limitations

The model deliberately uses only compact fields that can be supplied by the dashboard:

`TransactionAmt`, transaction hour/day-of-week, amount scale, missing-data count, product category, payment network, card type, purchaser/recipient email domain and device type.

This is useful for a reproducible prototype, but it is **not a production-grade payment gateway model**. Production systems would normally add carefully governed behavioral and velocity features, historical merchant/customer context, stronger identity signals and monitoring for distribution drift.

The dashboard's billing/shipping mismatch is a **contextual alert only**; it is not part of the trained ML score.

The user-friendly product labels are demo labels mapped to the dataset's `ProductCD` categories. They should not be interpreted as the original dataset's literal merchant taxonomy.

## Dataset

The training script expects the IEEE-CIS Fraud Detection files at:

```text
data_raw/train_transaction.csv
data_raw/train_identity.csv
```

The raw dataset is **not bundled in this submission**. Place the dataset files locally before retraining, subject to the dataset's applicable terms.

## Project structure

```text
razorshield/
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
├── MODEL_CARD.md
├── README.md
├── run_backend.bat
├── run_frontend.bat
└── train_model.py
```

## Run locally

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

Open the local Vite URL shown in the terminal.

### 3. Smoke test

With the backend running:

```bash
python tests/smoke_test.py
```

The smoke test checks `/health`, `/metrics`, and `/risk` and verifies that the response contains a valid defensive action and risk probability.

## Retrain

After placing the two IEEE-CIS CSV files under `data_raw/`:

```bash
python train_model.py
```

The script regenerates:

- `artifacts/fraud_model.joblib`
- `artifacts/metrics.json`

The train/validation/test ordering is chronological by `TransactionDT`, and the threshold is selected from validation predictions only.

## Defense-only design

RazorShield is intentionally limited to **risk detection and defensive decision support**. It does not provide methods to bypass fraud controls, manufacture fraudulent transactions, evade detection, or attack financial infrastructure.

## Responsible use

This is a hackathon prototype, not a financial decisioning system. Do not deploy it to automatically decline customers without appropriate validation, human oversight, fairness review, monitoring, security controls and merchant-specific calibration.
