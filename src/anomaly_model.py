# ML Part
# Machine learning model lives here
from math import isfinite
from sklearn.ensemble import IsolationForest


FEATURES = [
    "Revenue Growth (%)",
    "Net Profit Margin (%)",
    "Debt-to-Assets Ratio (%)",
    "Current Ratio (x)",
    "Operating Cash Flow Growth (%)"
]


def validate_vector(values):

    if len(values) != len(FEATURES):
        raise ValueError("Exactly five features are required.")

    for value in values:
        if type(value) not in (int, float) or not isfinite(value):
            raise ValueError("All features must be valid numbers.")


def train_detector(reference_rows):

    if len(reference_rows) < 50:
        raise ValueError("Insufficient reference observations.")

    for row in reference_rows:
        validate_vector(row)


    model = IsolationForest(
        n_estimators=100,
        contamination=0.05,
        random_state=42
    )

    model.fit(reference_rows)

    return model


def detect_anomaly(model, values):

    validate_vector(values)

    prediction = int(model.predict([values])[0])

    score = float(model.decision_function([values])[0])

    return {
        "is_anomaly": prediction == -1,
        "score": round(score, 4)
    }
