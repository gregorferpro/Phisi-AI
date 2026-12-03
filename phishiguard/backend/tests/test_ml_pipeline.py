import pandas as pd
import pytest

from app.ml.dataset import DatasetError, normalize_label, prepare_dataset
from app.ml.evaluation import compute_metrics
from app.ml.preprocessing import MAX_TEXT_CHARS, build_model_input, clean_text
from app.ml.training import select_best


def test_clean_text_normalizes_content():
    text = "<p>URGENT!</p> Visit https://evil.example/login or mail me@x.com &amp; pay 1,000 now"
    cleaned = clean_text(text)
    assert cleaned == "urgent visit urltoken or mail emailtoken pay numtoken now"


def test_clean_text_handles_empty_and_long_values():
    assert clean_text(None) == ""
    assert len(clean_text("a " * (MAX_TEXT_CHARS * 2))) <= MAX_TEXT_CHARS


def test_build_model_input_joins_subject_and_body():
    assert build_model_input("Asunto", "Cuerpo") == "Asunto\nCuerpo"
    assert build_model_input(None, "Cuerpo") == "Cuerpo"


@pytest.mark.parametrize("raw, expected", [
    ("Phishing Email", 1), ("Safe Email", 0), ("phishing", 1), ("ham", 0), (1, 1), (0.0, 0), ("spam", None),
])
def test_normalize_label(raw, expected):
    assert normalize_label(raw) == expected


def test_prepare_dataset_cleans_records():
    raw = pd.DataFrame({
        "Email Text": ["hola mundo", "hola mundo", None, "   ", "empty", "empty", "otro texto", "raro"],
        "Email Type": ["Safe Email", "Safe Email", "Safe Email", "Phishing Email",
                       "Safe Email", "Phishing Email", "Phishing Email", "desconocida"],
    })
    clean, report = prepare_dataset(raw)
    assert list(clean.columns) == ["text", "label"]
    assert report["removed"] == {
        "empty_text": 2, "unknown_label": 1, "conflicting_duplicates": 2, "duplicates": 1, "total": 6,
    }
    assert report["final_records"] == 2
    assert report["class_distribution"] == {"legitimo": 1, "phishing": 1}


def test_prepare_dataset_validates_columns_and_classes():
    with pytest.raises(DatasetError):
        prepare_dataset(pd.DataFrame({"foo": ["a"], "bar": ["b"]}))
    with pytest.raises(DatasetError):
        prepare_dataset(pd.DataFrame({"text": ["a", "b"], "label": ["phishing", "phishing"]}))


def test_compute_metrics_counts_errors():
    metrics = compute_metrics([0, 0, 1, 1], [0, 1, 0, 1], [0.1, 0.6, 0.4, 0.9])
    assert metrics["false_positives"] == 1 and metrics["false_negatives"] == 1
    assert metrics["confusion_matrix"]["matrix"] == [[1, 1], [1, 1]]
    assert metrics["accuracy"] == 0.5


def test_select_best_prefers_precision_on_ties():
    results = {
        "a": {"f1": {"mean": 0.900}, "precision": {"mean": 0.85}},
        "b": {"f1": {"mean": 0.898}, "precision": {"mean": 0.95}},
    }
    assert select_best(results)[0] == "b"
    results["b"]["f1"]["mean"] = 0.80
    assert select_best(results)[0] == "a"
