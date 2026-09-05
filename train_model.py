from pathlib import Path
import json, time
import numpy as np
import pandas as pd
import joblib
from sklearn.metrics import average_precision_score, roc_auc_score, precision_score, recall_score, f1_score, confusion_matrix
from lightgbm import LGBMClassifier, early_stopping, log_evaluation
ROOT=Path(__file__).resolve().parent; DATA=ROOT/'data_raw'; ART=ROOT/'artifacts'; ART.mkdir(exist_ok=True)
TX_COLS=['TransactionID','isFraud','TransactionDT','TransactionAmt','ProductCD','card4','card6','P_emaildomain','R_emaildomain']
ID_COLS=['TransactionID','DeviceType']
NUMERIC=['TransactionAmt','tx_hour','tx_day_of_week','amt_log1p','missing_count']
CATEGORICAL=['ProductCD','card4','card6','P_emaildomain','R_emaildomain','DeviceType']

def add_features(df):
    df=df.copy(); dt=pd.to_numeric(df['TransactionDT'],errors='coerce').fillna(0)
    df['tx_hour']=((dt//3600)%24).astype('int16'); df['tx_day_of_week']=((dt//86400+4)%7).astype('int8'); df['tx_day']=(dt//86400).astype('int32')
    df['amt_log1p']=np.log1p(pd.to_numeric(df['TransactionAmt'],errors='coerce').clip(lower=0)); df['missing_count']=df.isna().sum(axis=1).astype('int16')
    return df

def prepare(df,mappings=None,medians=None,fit=False):
    df=add_features(df)
    if fit: mappings={}; medians={}
    out=pd.DataFrame(index=df.index)
    for c in NUMERIC:
        s=pd.to_numeric(df[c],errors='coerce')
        if fit: medians[c]=float(s.median()) if s.notna().any() else 0.0
        out[c]=s.fillna(medians[c]).astype('float32')
    for c in CATEGORICAL:
        s=df[c].astype('string').fillna('__MISSING__')
        if fit: mappings[c]={str(v):int(i) for i,v in enumerate(pd.Index(s.unique()))}
        out[c]=s.map(mappings[c]).fillna(-1).astype('int32')
    return out,mappings,medians,list(out.columns)

def em(y,p,t):
    pred=(p>=t).astype(int); tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    return {'threshold':float(t),'precision':float(precision_score(y,pred,zero_division=0)),'recall':float(recall_score(y,pred,zero_division=0)),'f1':float(f1_score(y,pred,zero_division=0)),'fp':int(fp),'fn':int(fn),'tn':int(tn),'tp':int(tp),'fp_rate':float(fp/(fp+tn))}

def main():
    t=time.time(); print('Loading compact user-input feature set...')
    tx=pd.read_csv(DATA/'train_transaction.csv',usecols=TX_COLS); ident=pd.read_csv(DATA/'train_identity.csv',usecols=ID_COLS)
    df=tx.merge(ident,on='TransactionID',how='left').sort_values('TransactionDT').reset_index(drop=True)
    n=len(df); i1=int(n*.70); i2=int(n*.85)
    a,b,c=df.iloc[:i1].copy(),df.iloc[i1:i2].copy(),df.iloc[i2:].copy()
    y1=a.pop('isFraud').astype('int8'); y2=b.pop('isFraud').astype('int8'); y3=c.pop('isFraud').astype('int8')
    X1,maps,meds,features=prepare(a,fit=True); X2,_,_,_=prepare(b,maps,meds); X3,_,_,_=prepare(c,maps,meds)
    pos=int(y1.sum()); neg=len(y1)-pos
    model=LGBMClassifier(objective='binary',n_estimators=700,learning_rate=.035,num_leaves=31,min_child_samples=80,subsample=.85,colsample_bytree=.9,reg_alpha=.5,reg_lambda=1.5,scale_pos_weight=neg/max(pos,1),random_state=42,n_jobs=-1,verbosity=-1)
    model.fit(X1,y1,eval_set=[(X2,y2)],eval_metric='average_precision',callbacks=[early_stopping(60,verbose=False),log_evaluation(0)])
    p2=model.predict_proba(X2)[:,1]; p3=model.predict_proba(X3)[:,1]
    # Threshold selected ONLY on validation. Cost units are explicit and illustrative.
    candidates=[]
    for t in np.linspace(.05,.95,181):
        mm=em(y2,p2,t); candidates.append((10*mm['fn']+mm['fp'],mm))
    best=min(candidates,key=lambda x:x[0]); threshold=best[1]['threshold']
    result={'validation':{'average_precision':float(average_precision_score(y2,p2)),'roc_auc':float(roc_auc_score(y2,p2)),'selected_threshold':threshold,'metrics':best[1]},'test':{'average_precision':float(average_precision_score(y3,p3)),'roc_auc':float(roc_auc_score(y3,p3)),'metrics':em(y3,p3,threshold)},'cost_assumption':{'false_negative_cost':10.0,'false_positive_cost':1.0,'note':'Illustrative units for demo threshold selection; calibrate with real merchant loss data.'},'rows':{'total':n,'train':len(y1),'validation':len(y2),'test':len(y3)},'feature_count':len(features),'features':features}
    print(json.dumps(result,indent=2))
    joblib.dump({'model':model,'mappings':maps,'medians':meds,'features':features,'threshold':threshold},ART/'fraud_model.joblib',compress=3)
    (ART/'metrics.json').write_text(json.dumps(result,indent=2)); print('saved in',ART,'seconds',round(time.time()-t,1))
if __name__=='__main__': main()
