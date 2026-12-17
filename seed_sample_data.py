"""Optional: adds 6 sample machines with readings/predictions so the dashboard isn't empty."""
import random
from db import execute
from ml.predict import predict_risk

machines = [("Hydraulic Pump A","Pump","Plant 1"), ("Conveyor Motor B","Motor","Plant 1"),
            ("Air Compressor C","Compressor","Plant 2"), ("CNC Lathe D","CNC Machine","Workshop"),
            ("Cooling Fan E","Fan","Plant 2"), ("Boiler F","Boiler","Utility")]
random.seed(1)
for name, typ, loc in machines:
    eid = execute("INSERT INTO equipment (name,type,location,install_date,status) VALUES (%s,%s,%s,'2021-06-15','Active')",
                  (name, typ, loc))
    t, v, p, h = random.uniform(55, 100), random.uniform(2, 10), random.uniform(80, 135), random.uniform(500, 11000)
    prob, level = predict_risk(t, v, p, h)
    rid = execute("INSERT INTO sensor_readings (equipment_id,temperature,vibration,pressure,operating_hours) VALUES (%s,%s,%s,%s,%s)",
                  (eid, t, v, p, h))
    execute("INSERT INTO predictions (equipment_id,reading_id,failure_probability,risk_level) VALUES (%s,%s,%s,%s)",
            (eid, rid, prob, level))
    print(f"{name:20} {level:7} {prob:.0%}")
