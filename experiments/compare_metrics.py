"""Compare two metrics (rules and similarity) against my own labels.

Run from the project folder:  python experiments/compare_metrics.py
"""
import sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))

from chatbot import all_answers  # noqa: E402
from test_chatbot_rules import MY_LABELS, rule_check  # noqa: E402

# Reference answer for each question: the matching line of the returns policy.
POLICY = {
    1: "Most items can be returned within 30 days of delivery for a full refund, if they are unused and in the original packaging.",
    2: "Power tools (drills, saws, sanders) can be returned within 14 days of delivery, if they are unused and in the original packaging.",
    3: "Items marked Final Sale cannot be returned.",
    4: "Refunds go back to the original payment method within 5 to 7 business days after we receive the returned item.",
    5: "Return shipping is free if the item is faulty or we sent the wrong item. Otherwise the customer pays for return shipping.",
}
REFERENCE_FOR_QUESTION = {1: POLICY[1], 2: POLICY[2], 3: POLICY[4], 4: POLICY[5], 5: POLICY[3]}

SIMILARITY_THRESHOLD = 0.5


def similarity(answer, reference):
    return SequenceMatcher(None, answer.lower(), reference.lower()).ratio()


def outcome(label_good, metric_passed):
    if not label_good and not metric_passed:
        return "Caught a bad answer"
    if label_good and metric_passed:
        return "Passed a good answer"
    if not label_good and metric_passed:
        return "Missed a bad answer"
    return "Flagged a good answer"


OUTCOMES = ["Caught a bad answer", "Passed a good answer", "Missed a bad answer", "Flagged a good answer"]


def print_table(title, results):
    print(f"\n{title}")
    print(f"{'Outcome':<24}{'Count':<7}Example ids")
    for name in OUTCOMES:
        ids = [answer_id for answer_id, result in results if result == name]
        print(f"{name:<24}{len(ids):<7}{', '.join(ids) or '-'}")


def main():
    rows = sorted(all_answers(), key=lambda row: row["id"])
    rule_results, similarity_results = [], []

    print(f"{'id':<6}{'label':<7}{'rules':<7}{'similarity':<11}")
    for row in rows:
        answer_id, answer = row["id"], row["answer"]
        question = int(answer_id[1])
        label_good = MY_LABELS[answer_id]

        rules_passed = rule_check(row["question"], answer)
        score = similarity(answer, REFERENCE_FOR_QUESTION[question])
        similarity_passed = score >= SIMILARITY_THRESHOLD

        rule_results.append((answer_id, outcome(label_good, rules_passed)))
        similarity_results.append((answer_id, outcome(label_good, similarity_passed)))
        print(f"{answer_id:<6}{'good' if label_good else 'bad':<7}"
              f"{'pass' if rules_passed else 'fail':<7}{score:.2f} {'pass' if similarity_passed else 'fail'}")

    print_table("Rules", rule_results)
    print_table(f"Similarity (threshold {SIMILARITY_THRESHOLD})", similarity_results)


if __name__ == "__main__":
    main()
