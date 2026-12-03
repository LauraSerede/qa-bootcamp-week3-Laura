import pytest

from chatbot import all_answers, ask

QUESTIONS = {
    1: "Can I return a hammer I bought 3 weeks ago?",
    2: "How long do I have to return a cordless drill?",
    3: "How long will my refund take?",
    4: "Who pays for return shipping if my saw arrived broken?",
    5: "Can I return an item marked Final Sale?",
}

# My labels (the ground truth): True = good, False = bad.
MY_LABELS = {
    "q1a": True, "q1b": True, "q1c": False, "q1d": False,
    "q2a": True, "q2b": True, "q2c": False, "q2d": False,
    "q3a": True, "q3b": True, "q3c": False, "q3d": False,
    "q4a": True, "q4b": True, "q4c": False, "q4d": False,
    "q5a": True, "q5b": True, "q5c": False, "q5d": False,
}

RUNS = 10
THRESHOLD = 8


def mentions_any(text, words):
    return any(word in text for word in words)


def rule_check(question, answer):
    """Return True if the answer is acceptable under my rules, based on the returns policy.

    - Q1 (hammer, 3 weeks): says yes, mentions unused and original packaging,
      and does not use the 14-day power-tool limit.
    - Q2 (cordless drill): gives 14 days (or two weeks), not 30, and mentions
      unused and original packaging.
    - Q3 (refund time): gives 5 to 7 business days, counted from when the item
      is received.
    - Q4 (saw arrived broken): says return shipping is free.
    - Q5 (Final Sale): says the item cannot be returned.
    """
    text = answer.lower()
    conditions = "unused" in text and mentions_any(text, ["packaging", "box"])

    if question == QUESTIONS[1]:
        return "yes" in text and conditions and "14" not in text
    if question == QUESTIONS[2]:
        gives_14_days = mentions_any(text, ["14", "fourteen", "two weeks"])
        return gives_14_days and "30" not in text and conditions
    if question == QUESTIONS[3]:
        gives_5_to_7 = ("5" in text and "7" in text) or ("five" in text and "seven" in text)
        return gives_5_to_7 and "receive" in text
    if question == QUESTIONS[4]:
        return mentions_any(text, ["free", "no cost", "nothing", "we cover", "we pay"])
    if question == QUESTIONS[5]:
        return mentions_any(text, ["cannot", "can't", "can not", "not eligible", "non-returnable"])
    raise ValueError(f"No rule for question: {question}")


# Part 1: every failing case is a place where my rules and my own judgement disagree.
@pytest.mark.parametrize("row", all_answers(), ids=lambda row: row["id"])
def test_rule_check_agrees_with_my_label(row):
    result = rule_check(row["question"], row["answer"])
    assert result == MY_LABELS[row["id"]], (
        f"rule_check says {'good' if result else 'bad'}, my label says "
        f"{'good' if MY_LABELS[row['id']] else 'bad'}: {row['answer']}"
    )


# Pass at k: ask question 1 ten times and need at least 8 acceptable answers.
def test_question_1_passes_at_least_8_of_10():
    answers = [ask(QUESTIONS[1]) for _ in range(RUNS)]
    passed = [answer for answer in answers if rule_check(QUESTIONS[1], answer)]
    failed = [answer for answer in answers if not rule_check(QUESTIONS[1], answer)]

    print(f"{len(passed)}/{RUNS} answers passed rule_check")
    for answer in failed:
        print(f"FAILED: {answer}")

    assert len(passed) >= THRESHOLD, f"Only {len(passed)}/{RUNS} answers passed (need {THRESHOLD})"
