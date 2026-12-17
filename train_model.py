import os, joblib, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

here = os.path.dirname(__file__)
df = pd.read_csv(os.path.join(here, "machine_data.csv"))
FEATURES = ["temperature", "vibration", "pressure", "operating_hours"]
X, y = df[FEATURES], df["failure"]
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

models = {
    "Logistic Regression": LogisticRegression(max_iter=1000, class_weight="balanced"),
    "Decision Tree": DecisionTreeClassifier(max_depth=6, class_weight="balanced", random_state=42),
    "Random Forest": RandomForestClassifier(n_estimators=200, max_depth=10, class_weight="balanced", random_state=42),
}
print(f"{'Model':22}{'Acc':>8}{'Prec':>8}{'Recall':>8}{'F1':>8}")
for name, m in models.items():
    m.fit(Xtr, ytr); p = m.predict(Xte)
    print(f"{name:22}{accuracy_score(yte,p):8.3f}{precision_score(yte,p):8.3f}"
          f"{recall_score(yte,p):8.3f}{f1_score(yte,p):8.3f}")

best = models["Random Forest"]
print("\nConfusion matrix (Random Forest):\n", confusion_matrix(yte, best.predict(Xte)))
print("\nFeature importance:")
for f, i in sorted(zip(FEATURES, best.feature_importances_), key=lambda t: -t[1]):
    print(f"  {f:16}{i:.3f}")
joblib.dump(best, os.path.join(here, "model.pkl"))
print("\nSaved ml/model.pkl")
