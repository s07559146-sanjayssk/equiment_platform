import os, joblib, pandas as pd

_model = None
FEATURES = ["temperature", "vibration", "pressure", "operating_hours"]

def _load():
    global _model
    if _model is None:
        _model = joblib.load(os.path.join(os.path.dirname(__file__), "model.pkl"))
    return _model

def risk_level(p):
    if p < 0.30: return "Low"
    if p <= 0.60: return "Medium"
    return "High"

def predict_risk(temperature, vibration, pressure, operating_hours):
    row = pd.DataFrame([[temperature, vibration, pressure, operating_hours]], columns=FEATURES)
    p = float(_load().predict_proba(row)[0][1])
    return round(p, 4), risk_level(p)
