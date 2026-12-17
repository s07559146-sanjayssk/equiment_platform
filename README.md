# Intelligent Industrial Equipment Failure Prediction & Maintenance Scheduling Platform

Stack: Python, Flask, scikit-learn (Random Forest), MySQL, HTML/CSS/Bootstrap, Chart.js

## Setup
1. Install Python 3.9+ and MySQL Server.
2. `python -m venv venv` then activate it
   (Windows: `venv\Scripts\activate`, Linux/Mac: `source venv/bin/activate`)
3. `pip install -r requirements.txt`
4. Edit `config.py` and set your MySQL password.
5. Create the database: `mysql -u root -p < schema.sql`
6. Train the model:
   `python ml/generate_data.py`
   `python ml/train_model.py`
7. (Optional) Load sample machines: `python seed_sample_data.py`
8. Run: `python app.py` and open http://127.0.0.1:5000

Default login: **admin / admin123** (change it in `config.py` before first run).

## Risk levels
Failure probability < 30% = Low, 30-60% = Medium, > 60% = High.
High-risk predictions automatically schedule a maintenance task 2 days ahead.

## Note on the dataset
Vibration and pressure are not in public datasets, so `ml/generate_data.py` creates a
synthetic dataset (rule + noise). To use real data, replace `ml/machine_data.csv`
(columns: temperature, vibration, pressure, operating_hours, failure) and retrain.
