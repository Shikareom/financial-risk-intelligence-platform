from random import Random

from src.anomaly_model import (
    train_detector,
    detect_anomaly
)


rng = Random(42)

reference_rows = []

for _ in range(200):

    row = [
        rng.uniform(-5, 15),
        rng.uniform(8, 25),
        rng.uniform(10, 45),
        rng.uniform(1.3, 3),
        rng.uniform(-5, 20)
    ]

    reference_rows.append(row)


model = train_detector(reference_rows)

typical_company = [5, 16, 27, 2, 8]

unusual_company = [-60, -35, 95, 0.15, -85]

print("SYNTHETIC ML EXPERIMENT")
print("Training observations:", len(reference_rows))

print(
    "Typical example:",
    detect_anomaly(model, typical_company)
)

print(
    "Unusual example:",
    detect_anomaly(model, unusual_company)
)