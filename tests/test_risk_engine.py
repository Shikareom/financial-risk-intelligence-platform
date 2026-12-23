from src.risk_engine import detect_risks


def test_negative_revenue():

    metrics = {
        "Revenue Growth (%)": {
            "status": "analyzed",
            "value": -20
        }
    }

    findings = detect_risks(metrics, {})

    assert findings["Revenue Growth (%)"]["status"] == "review"


def test_positive_revenue():

    metrics = {
        "Revenue Growth (%)": {
            "status": "analyzed",
            "value": 10
        }
    }

    findings = detect_risks(metrics, {})

    assert findings["Revenue Growth (%)"]["status"] == "not_flagged"


def test_missing_metric():

    findings = detect_risks({}, {})

    assert findings["Current Ratio (x)"]["status"] == "unavailable"