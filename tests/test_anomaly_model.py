import pytest

from src.anomaly_model import (
    validate_vector,
    train_detector
)


def test_invalid_feature_count():

    with pytest.raises(ValueError):
        validate_vector([1, 2])


def test_missing_feature():

    with pytest.raises(ValueError):
        validate_vector([1, 2, None, 4, 5])


def test_insufficient_training_data():

    with pytest.raises(ValueError):
        train_detector([[1, 2, 3, 4, 5]])