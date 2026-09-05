import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './styles.css';

const API = 'http://localhost:8000';

const PRODUCT_TYPES = [
  ['Electronics', 'W'], ['Clothing & Fashion', 'C'], ['Grocery', 'H'],
  ['Home & Kitchen', 'R'], ['Beauty & Personal Care', 'S'], ['Travel & Tickets', 'W'],
  ['Digital Goods', 'C'], ['Gaming', 'H'], ['Subscription', 'R'], ['Other', 'S']
];

const initial = {
  transaction_id: 'DEMO-TXN-001', amount: '2500',
  transaction_date: new Date().toISOString().slice(0, 10), transaction_time: '14:30',
  product_type: 'Electronics', payment_network: 'visa', card_type: 'debit',
  email_domain: 'gmail.com', device_type: 'desktop',
  billing_location: 'Hyderabad', shipping_location: 'Hyderabad'
};

function App() {
  const [form, setForm] = useState(initial);
  const [result, setResult] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => { fetch(`${API}/metrics`).then(r => r.json()).then(setMetrics).catch(() => {}); }, []);
  const update = (key, value) => setForm(f => ({ ...f, [key]: value }));

  async function analyze(e) {
    e.preventDefault(); setLoading(true); setError(''); setResult(null);
    try {
      const product = PRODUCT_TYPES.find(([label]) => label === form.product_type);
      const response = await fetch(`${API}/risk`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...form, amount: Number(form.amount), product_type: product?.[1] || 'S' })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Request failed');
      setResult(data);
    } catch (err) { setError(`${err.message} — start FastAPI on port 8000.`); }
    finally { setLoading(false); }
  }

  const test = metrics?.test;
  const stat = test?.metrics;
  const cost = stat ? stat.false_positive_cost_units + stat.false_negative_cost_units : null;

  return <div className="app">
    <header>
      <div><span className="shield">◆</span><span className="brand">RAZORSHIELD</span><span className="tag">AI RISK MANAGER</span></div>
      <div className="status"><i /> Defense-only transaction screening</div>
    </header>

    <main>
      <section className="hero">
        <div>
          <p className="eyebrow">MERCHANT LOSS PREVENTION</p>
          <h1>Analyze a transaction<br /><em>before it becomes a loss.</em></h1>
          <p className="sub">A measurable fraud-risk detector with a validation-selected threshold and a completely untouched chronological test set.</p>
        </div>
        <div className="metrics">
          {test && <>
            <Metric value={`${(test.average_precision * 100).toFixed(1)}%`} label="Test PR-AUC" />
            <Metric value={`${(stat.precision * 100).toFixed(1)}%`} label="Test Precision" />
            <Metric value={`${(stat.recall * 100).toFixed(1)}%`} label="Test Recall" />
            <Metric value={`${(stat.fp_rate * 100).toFixed(1)}%`} label="False-positive rate" />
          </>}
        </div>
      </section>

      <div className="grid">
        <form className="panel form" onSubmit={analyze}>
          <div className="panelhead"><div><span className="num">01</span><h2>Transaction input</h2></div><span className="hint">No real card number required</span></div>
          <div className="fields">
            <Field label="Transaction ID"><input value={form.transaction_id} onChange={e => update('transaction_id', e.target.value)} /></Field>
            <Field label="Amount (₹)"><input type="number" min="1" value={form.amount} onChange={e => update('amount', e.target.value)} required /></Field>
            <Field label="Transaction date"><input type="date" value={form.transaction_date} onChange={e => update('transaction_date', e.target.value)} required /></Field>
            <Field label="Transaction time"><input type="time" value={form.transaction_time} onChange={e => update('transaction_time', e.target.value)} required /></Field>
            <Field label="Product type"><select value={form.product_type} onChange={e => update('product_type', e.target.value)}>{PRODUCT_TYPES.map(([label]) => <option key={label}>{label}</option>)}</select></Field>
            <Field label="Payment network"><select value={form.payment_network} onChange={e => update('payment_network', e.target.value)}><option>visa</option><option>mastercard</option><option>american express</option><option>discover</option></select></Field>
            <Field label="Card type"><select value={form.card_type} onChange={e => update('card_type', e.target.value)}><option>debit</option><option>credit</option><option>charge card</option></select></Field>
            <Field label="Email domain"><input value={form.email_domain} onChange={e => update('email_domain', e.target.value)} placeholder="gmail.com" /></Field>
            <Field label="Device type"><select value={form.device_type} onChange={e => update('device_type', e.target.value)}><option>desktop</option><option>mobile</option></select></Field>
            <Field label="Billing location"><input value={form.billing_location} onChange={e => update('billing_location', e.target.value)} placeholder="Hyderabad" /></Field>
            <Field label="Shipping location"><input value={form.shipping_location} onChange={e => update('shipping_location', e.target.value)} placeholder="Hyderabad" /></Field>
          </div>
          <p className="privacy">Token-free demo: no PAN, CVV, password, or payment instrument identifier is collected. Billing/shipping mismatch is contextual only and does not change the ML score.</p>
          <button className="analyze" disabled={loading}>{loading ? 'ANALYZING…' : 'ANALYZE RISK →'}</button>
          {error && <div className="error">{error}</div>}
        </form>

        <section className="panel result">{!result ? <div className="empty"><div className="orb">◈</div><h2>Awaiting analysis</h2><p>Run the detector to receive a risk score, probability, tier, defensive action, model signals and contextual alerts.</p></div> : <Result r={result} />}</section>
      </div>

      <section className="evaluation panel">
        <div className="evalhead"><div><span className="num">02</span><h2>Held-out evaluation</h2></div><span className="badge">Threshold {metrics?.validation?.selected_threshold ?? '—'} · validation only</span></div>
        {test && <div className="evalgrid">
          <Stat label="PR-AUC" value={test.average_precision.toFixed(4)} />
          <Stat label="ROC-AUC" value={test.roc_auc.toFixed(4)} />
          <Stat label="F1" value={`${(stat.f1 * 100).toFixed(1)}%`} />
          <Stat label="TP / FP" value={`${stat.tp.toLocaleString()} / ${stat.fp.toLocaleString()}`} />
          <Stat label="TN / FN" value={`${stat.tn.toLocaleString()} / ${stat.fn.toLocaleString()}`} />
          <Stat label="Error cost" value={`${cost.toLocaleString()} units`} />
        </div>}
        <p className="costnote"><strong>Cost model:</strong> FN = 10 units · FP = 1 unit. These are illustrative optimization units, not rupees. The 0.07 threshold was selected on validation predictions; the test set is used only for final reporting.</p>
      </section>

      <section className="method"><div><span className="num">03</span><h2>Defense-only decision flow</h2><p>The model combines 11 compact, dashboard-supplied features. It produces a probability and a human-review-oriented action. The prototype is not intended for unattended production declines.</p></div><div className="flow"><span>INPUT</span><b>→</b><span>FEATURES</span><b>→</b><span>LIGHTGBM</span><b>→</b><span>RISK</span><b>→</b><span>APPROVE / VERIFY / REVIEW</span></div></section>
    </main>
    <footer>RazorShield · Defense-only prototype · IEEE-CIS Fraud Detection · Chronological 70/15/15 split · Test metrics reported without threshold tuning on test data.</footer>
  </div>;
}

function Metric({ value, label }) { return <div><b>{value}</b><span>{label}</span></div>; }
function Stat({ label, value }) { return <div className="stat"><span>{label}</span><b>{value}</b></div>; }
function Field({ label, children }) { return <label>{label}{children}</label>; }
function Result({ r }) { return <div className="resultin">
  <div className="resulttop"><div><span className="num">04</span><h2>Risk decision</h2></div><span className={`pill ${r.risk_level.toLowerCase()}`}>{r.risk_level}</span></div>
  <div className="score"><div className="scoreval">{r.risk_score}<small>/100</small></div><div><span>Fraud probability</span><b>{(r.fraud_probability * 100).toFixed(1)}%</b><small>Threshold {r.threshold}</small></div></div>
  <div className="action"><span>Recommended action</span><strong>{r.action}</strong></div>
  <div className="reasons"><h3>ML signals</h3>{r.reasons.map((reason, i) => <div key={i}>✦ {reason}</div>)}</div>
  {r.contextual_alerts?.map((alert, i) => <div className="context" key={i}>ⓘ {alert}</div>)}
</div>; }

createRoot(document.getElementById('root')).render(<App />);
