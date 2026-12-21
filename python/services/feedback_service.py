# Stores Feedback 
import csv
from pathlib import Path
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parent.parent

FEEDBACK_FILE = BASE_DIR / "data" / "assistant_feedback.csv"


def save_feedback(question, answer, rating):

    FEEDBACK_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    file_exists = FEEDBACK_FILE.exists()

    with open(
        FEEDBACK_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        if not file_exists:

            writer.writerow([
                "timestamp",
                "question",
                "answer",
                "rating"
            ])

        writer.writerow([
            datetime.now(timezone.utc).isoformat(),
            question,
            answer,
            rating
        ])

    return True