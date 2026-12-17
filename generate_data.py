"""Creates a synthetic dataset (rule + noise) because public datasets lack vibration/pressure."""
import numpy as np, pandas as pd, os

rng = np.random.default_rng(42)
N = 5000
temperature = rng.normal(70, 12, N).clip(30, 120)          # deg C
vibration = rng.gamma(4, 1.1, N).clip(0.5, 15)              # mm/s
pressure = rng.normal(100, 15, N).clip(40, 160)             # psi
operating_hours = rng.uniform(0, 12000, N)                  # hours

z = (-5.5
     + 0.25 * np.maximum(temperature - 75, 0)
     + 0.90 * np.maximum(vibration - 5, 0)
     + 0.12 * np.maximum(np.abs(pressure - 100) - 15, 0)
     + 0.0007 * np.maximum(operating_hours - 6000, 0))
prob = 1 / (1 + np.exp(-z))
failure = (rng.random(N) < prob).astype(int)

df = pd.DataFrame({"temperature": temperature.round(1), "vibration": vibration.round(2),
                   "pressure": pressure.round(1), "operating_hours": operating_hours.round(0),
                   "failure": failure})
out = os.path.join(os.path.dirname(__file__), "machine_data.csv")
df.to_csv(out, index=False)
print(f"Saved {len(df)} rows to {out} | failure rate = {failure.mean():.1%}")
