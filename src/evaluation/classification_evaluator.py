
import json
from pathlib import Path
from collections import Counter


# ---------------------------------------------------------
# 1. Project paths
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CLASSIFICATION_FILE = (
    PROJECT_ROOT / "test_data" / "classification_results.json"
)

EXPECTED_FILE = (
    PROJECT_ROOT / "test_data" / "expected_results.json"
)

OUTPUT_FILE = (
    PROJECT_ROOT / "test_data" / "classification_evaluation.json"
)


# ---------------------------------------------------------
# 2. Load JSON files
# ---------------------------------------------------------

def load_json(file_path):
    """Read a JSON file and return its contents."""

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def extract_records(data, file_description):
    """
    Support a JSON list or a dictionary containing a list
    under a recognised records key.
    """

    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for key in ("results", "classifications", "records", "data"):
            if isinstance(data.get(key), list):
                return data[key]

    raise ValueError(
        f"Could not find a list of records in {file_description}"
    )


# ---------------------------------------------------------
# 3. Normalise scenario IDs
# ---------------------------------------------------------

def normalise_scenario_id(scenario_id):
    """
    Convert IDs into a common format.

    Example:
        login;scn-003 -> SCN-003
        SCN-003       -> SCN-003
    """

    if not isinstance(scenario_id, str) or not scenario_id.strip():
        raise ValueError("Scenario ID must be a non-empty string")

    normalised = scenario_id.strip()

    if ";" in normalised:
        normalised = normalised.rsplit(";", 1)[1]

    return normalised.strip().upper()


# ---------------------------------------------------------
# 4. Normalise category names
# ---------------------------------------------------------

CATEGORY_ALIASES = {
    "synchronization_issue": "synchronization",
    "api_backend_issue": "api_backend",
    "locator_issue": "locator",
    "environment_issue": "environment",
    "test_data_issue": "test_data",
    "application_defect_issue": "application_defect",
}


def normalise_category(category):
    """
    Make expected and predicted category names comparable.

    Example:
        synchronization_issue -> synchronization
        locator               -> locator
    """

    if not isinstance(category, str) or not category.strip():
        raise ValueError("Category must be a non-empty string")

    category = category.strip().lower()

    return CATEGORY_ALIASES.get(category, category)


# ---------------------------------------------------------
# 5. Match AI predictions with expected results
# ---------------------------------------------------------

def create_record_map(records, source_name, is_prediction):
    """
    Create a dictionary indexed by normalised scenario ID.

    This allows us to match records even if their original
    JSON ordering or ID formats are different.
    """

    record_map = {}

    for record in records:

        scenario_id = normalise_scenario_id(record["scenario_id"])

        if scenario_id in record_map:
            raise ValueError(
                f"Duplicate scenario ID {scenario_id} in {source_name}"
            )

        if is_prediction:
            category = record["classification"]["category"]
        else:
            category = record["expected_category"]

        record_map[scenario_id] = normalise_category(category)

    return record_map


def match_classifications(predictions, expected):
    """Match predictions and expected categories by scenario ID."""

    prediction_map = create_record_map(
        predictions, "classification results", True
    )

    expected_map = create_record_map(
        expected, "expected results", False
    )

    common_ids = sorted(
        set(prediction_map) & set(expected_map)
    )

    missing_predictions = sorted(
        set(expected_map) - set(prediction_map)
    )

    unexpected_predictions = sorted(
        set(prediction_map) - set(expected_map)
    )

    matches = []

    for scenario_id in common_ids:
        matches.append({
            "scenario_id": scenario_id,
            "expected_category": expected_map[scenario_id],
            "predicted_category": prediction_map[scenario_id],
            "correct": (
                expected_map[scenario_id] == prediction_map[scenario_id]
            )
        })

    return {
        "matches": matches,
        "missing_predictions": missing_predictions,
        "unexpected_predictions": unexpected_predictions,
    }


# ---------------------------------------------------------
# 6. Calculate accuracy
# ---------------------------------------------------------

def calculate_accuracy(matches):
    """Calculate the percentage of correct predictions."""

    if not matches:
        return 0.0

    correct = sum(match["correct"] for match in matches)

    return round(correct / len(matches), 4)


# ---------------------------------------------------------
# 7. Calculate precision, recall and F1
# ---------------------------------------------------------

def calculate_category_metrics(matches):
    """
    Calculate precision, recall and F1 for each category.

    Precision:
        Of all predictions for a category, how many were correct?

    Recall:
        Of all actual scenarios in a category, how many were found?

    F1:
        Harmonic mean of precision and recall.
    """

    categories = sorted({
        match["expected_category"] for match in matches
    } | {
        match["predicted_category"] for match in matches
    })

    metrics = {}

    for category in categories:

        true_positive = sum(
            1 for match in matches
            if match["expected_category"] == category
            and match["predicted_category"] == category
        )

        false_positive = sum(
            1 for match in matches
            if match["predicted_category"] == category
            and match["expected_category"] != category
        )

        false_negative = sum(
            1 for match in matches
            if match["expected_category"] == category
            and match["predicted_category"] != category
        )

        precision = (
            true_positive / (true_positive + false_positive)
            if true_positive + false_positive else 0.0
        )

        recall = (
            true_positive / (true_positive + false_negative)
            if true_positive + false_negative else 0.0
        )

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )

        metrics[category] = {
            "true_positive": true_positive,
            "false_positive": false_positive,
            "false_negative": false_negative,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
        }

    return metrics


# ---------------------------------------------------------
# 8. Generate confusion matrix
# ---------------------------------------------------------

def generate_confusion_matrix(matches):
    """
    Rows represent actual categories.
    Columns represent predicted categories.
    """

    categories = sorted({
        match["expected_category"] for match in matches
    } | {
        match["predicted_category"] for match in matches
    })

    matrix = {
        actual: {predicted: 0 for predicted in categories}
        for actual in categories
    }

    for match in matches:
        actual = match["expected_category"]
        predicted = match["predicted_category"]

        matrix[actual][predicted] += 1

    return matrix


# ---------------------------------------------------------
# 9. Run complete evaluation
# ---------------------------------------------------------

def evaluate_classifications(
    classification_file=CLASSIFICATION_FILE,
    expected_file=EXPECTED_FILE,
):
    """Run the complete classification evaluation."""

    predictions = extract_records(
        load_json(classification_file),
        "classification results"
    )

    expected = extract_records(
        load_json(expected_file),
        "expected results"
    )

    comparison = match_classifications(predictions, expected)

    matches = comparison["matches"]

    if not matches:
        raise ValueError(
            "No matching scenario IDs found. Evaluation cannot continue."
        )

    accuracy = calculate_accuracy(matches)

    category_metrics = calculate_category_metrics(matches)

    confusion_matrix = generate_confusion_matrix(matches)

    return {
        "total_predictions": len(predictions),
        "total_expected": len(expected),
        "matched_scenarios": len(matches),
        "correct_predictions": sum(
            match["correct"] for match in matches
        ),
        "incorrect_predictions": sum(
            not match["correct"] for match in matches
        ),
        "accuracy": accuracy,
        "accuracy_percentage": round(accuracy * 100, 2),
        "missing_predictions": comparison["missing_predictions"],
        "unexpected_predictions": comparison["unexpected_predictions"],
        "category_metrics": category_metrics,
        "confusion_matrix": confusion_matrix,
        "scenario_comparisons": matches,
    }


# ---------------------------------------------------------
# 10. Save evaluation report
# ---------------------------------------------------------

def save_evaluation_report(report, output_file=OUTPUT_FILE):
    """Save the evaluation results as JSON."""

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print(f"\nEvaluation report saved to: {output_file}")


# ---------------------------------------------------------
# 11. Display evaluation summary
# ---------------------------------------------------------

def print_evaluation_summary(report):
    """Print a readable summary in the terminal."""

    print("\n========== CLASSIFICATION EVALUATION ==========")

    print(f"Total predictions     : {report['total_predictions']}")
    print(f"Total expected        : {report['total_expected']}")
    print(f"Matched scenarios     : {report['matched_scenarios']}")
    print(f"Correct predictions   : {report['correct_predictions']}")
    print(f"Incorrect predictions : {report['incorrect_predictions']}")

    print(f"\nOverall accuracy      : {report['accuracy_percentage']}%")

    print("\n---------- CATEGORY METRICS ----------")

    for category, values in report["category_metrics"].items():

        print(f"\nCategory: {category}")
        print(f"Precision : {values['precision']}")
        print(f"Recall    : {values['recall']}")
        print(f"F1 score  : {values['f1_score']}")

    print("\n---------- CONFUSION MATRIX ----------")

    for actual, predictions in report["confusion_matrix"].items():
        print(f"{actual}: {predictions}")

    print("\n---------- RECORD MATCHING ----------")
    print(f"Missing predictions   : {report['missing_predictions']}")
    print(f"Unexpected predictions: {report['unexpected_predictions']}")


# ---------------------------------------------------------
# 12. Script entry point
# ---------------------------------------------------------

if __name__ == "__main__":

    evaluation_report = evaluate_classifications()

    print_evaluation_summary(evaluation_report)

    save_evaluation_report(evaluation_report)
