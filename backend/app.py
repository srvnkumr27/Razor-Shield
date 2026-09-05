from pathlib import Path
from datetime import datetime
import math, json
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'artifacts'
BUNDLE=joblib.load(ART/'fraud_model.joblib')
MODEL=BUNDLE['model']; MAPPINGS=BUNDLE['mappings']; MEDIANS=BUNDLE['medians']; THRESHOLD=float(BUNDLE['threshold'])

app=FastAPI(title='RazorShield AI Risk Manager', version='1.1.0')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_credentials=False, allow_methods=['*'], allow_headers=['*'])

class Transaction(BaseModel):
    transaction_id: str = Field(default='DEMO-TXN-001')
    amount: float = Field(gt=0, le=100000000)
    transaction_date: str
    transaction_time: str
    product_type: str
    payment_network: str
    card_type: str
    email_domain: str
    device_type: str
    billing_location: str = ''
    shipping_location: str = ''

class RiskResponse(BaseModel):
    transaction_id: str
    risk_score: float
    fraud_probability: float
    risk_level: str
    action: str
    reasons: list[str]
    contextual_alerts: list[str]
    threshold: float

def category_code(col, value):
    key=str(value or '__MISSING__')
    return MAPPINGS[col].get(key, -1)

def build_frame(t: Transaction):
    try:
        dt=datetime.strptime(f'{t.transaction_date} {t.transaction_time}', '%Y-%m-%d %H:%M')
    except ValueError as e:
        raise HTTPException(400,'Use date YYYY-MM-DD and time HH:MM.') from e
    row={
        'TransactionAmt':float(t.amount),
        'tx_hour':dt.hour,
        'tx_day_of_week':(dt.weekday()+1)%7,  # consistent weekly cycle only
        'amt_log1p':math.log1p(float(t.amount)),
        'missing_count':0,
        'ProductCD':category_code('ProductCD',t.product_type),
        'card4':category_code('card4',t.payment_network.lower()),
        'card6':category_code('card6',t.card_type.lower()),
        'P_emaildomain':category_code('P_emaildomain',t.email_domain.lower()),
        'R_emaildomain':category_code('R_emaildomain',t.email_domain.lower()),
        'DeviceType':category_code('DeviceType',t.device_type.lower()),
    }
    return pd.DataFrame([row], columns=BUNDLE['features']), dt

def model_reasons(X):
    contrib=MODEL.predict(X,pred_contrib=True)[0]
    names=BUNDLE['features']
    pairs=sorted(zip(names,contrib[:-1]),key=lambda z:z[1],reverse=True)
    labels={'TransactionAmt':'transaction amount','tx_hour':'transaction time','tx_day_of_week':'day-of-week pattern','amt_log1p':'amount scale','ProductCD':'product type','card4':'payment network','card6':'card type','P_emaildomain':'purchaser email domain','R_emaildomain':'recipient email domain','DeviceType':'device type','missing_count':'missing-data pattern'}
    positive=[(labels.get(k,k),v) for k,v in pairs if v>0]
    if not positive: return ['The score comes from the combined model signal rather than one dominant feature']
    return [f'{name.capitalize()} increased model risk' for name,_ in positive[:4]]

@app.get('/health')
def health(): return {'status':'ok','model':'LightGBM','threshold':THRESHOLD}

@app.get('/metrics')
def metrics():
    return json.loads((ART/'metrics.json').read_text())

@app.post('/risk', response_model=RiskResponse)
def risk(t: Transaction):
    X,_=build_frame(t)
    p=float(MODEL.predict_proba(X)[0,1])
    score=round(p*100,1)
    # Risk tiers are anchored to the validation-selected review threshold.
    # Low is reserved for clearly lower-risk scores; medium is the verification band.
    low_cutoff=min(0.03, THRESHOLD*0.5)
    if p < low_cutoff: level,action='LOW','APPROVE'
    elif p < THRESHOLD: level,action='MEDIUM','VERIFY'
    else: level,action='HIGH','REVIEW'
    alerts=[]
    if t.billing_location and t.shipping_location and t.billing_location.strip().lower()!=t.shipping_location.strip().lower():
        alerts.append('Location mismatch is shown as contextual information; it is not included in the trained ML score.')
    return RiskResponse(transaction_id=t.transaction_id,risk_score=score,fraud_probability=round(p,4),risk_level=level,action=action,reasons=model_reasons(X),contextual_alerts=alerts,threshold=THRESHOLD)
