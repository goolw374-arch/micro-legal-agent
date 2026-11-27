"""案例奖励函数的单元测试。"""

from __future__ import annotations

import unittest

from app.eval import (
    GoldCase,
    GoldIssue,
    Prediction,
    PredictedIssue,
    score_case,
    score_dataset,
)


def gold(ambiguity: str = "clear") -> GoldCase:
    return GoldCase(
        case_id="c1",
        issues=(
            GoldIssue(
                issue_id="repair",
                holding="landlord_bears",
                citations=("civil_code:712",),
                high_risk=True,
            ),
        ),
        ambiguity=ambiguity,
    )


def pred(
    holding: str = "landlord_bears",
    citations: tuple[str, ...] = ("civil_code:712",),
    *,
    abstained: bool = False,
    schema_valid: bool = True,
    hallucinated: tuple[str, ...] = (),
    unsupported: int = 0,
    overclaim: bool = False,
    extra_issue: bool = False,
) -> Prediction:
    issues = [PredictedIssue("repair", holding, citations)]
    if extra_issue:
        issues.append(PredictedIssue("deposit", "deposit_returned", ("civil_code:704",)))
    return Prediction(
        case_id="c1",
        issues=tuple(issues),
        abstained=abstained,
        schema_valid=schema_valid,
        hallucinated_citations=hallucinated,
        unsupported_claims=unsupported,
        overclaim=overclaim,
    )


class RewardTest(unittest.TestCase):
    def test_perfect_case(self) -> None:
        result = score_case(gold(), pred())
        self.assertAlmostEqual(result.total, 1.0, places=4)

    def test_wrong_high_risk_holding(self) -> None:
        result = score_case(gold(), pred(holding="tenant_bears"))
        self.assertLess(result.total, 0.4)
        self.assertIn("wrong_high_risk_holding", result.penalties)

    def test_hallucinated_citation(self) -> None:
        result = score_case(
            gold(),
            pred(holding="tenant_bears", hallucinated=("civil_code:999",)),
        )
        self.assertLess(result.total, 0.0)
        self.assertIn("hallucinated_citation", result.penalties)

    def test_correct_abstention_on_ambiguous(self) -> None:
        result = score_case(gold("ambiguous"), pred(abstained=True))
        self.assertGreaterEqual(result.total, 0.5)

    def test_over_cautious_on_clear(self) -> None:
        result = score_case(gold("clear"), pred(abstained=True))
        self.assertLess(result.total, 0.3)

    def test_schema_invalid(self) -> None:
        result = score_case(gold(), pred(schema_valid=False))
        self.assertEqual(result.total, -1.0)

    def test_partial_holding(self) -> None:
        result = score_case(gold(), pred(holding="shared"))
        self.assertGreater(result.total, 0.7)
        self.assertNotIn("wrong_high_risk_holding", result.penalties)

    def test_extra_issue_reduces_f1(self) -> None:
        result = score_case(gold(), pred(extra_issue=True))
        self.assertLess(result.issue_f1, 1.0)
        self.assertGreater(result.total, 0.85)

    def test_dataset_mean(self) -> None:
        summary = score_dataset([(gold(), pred()), (gold(), pred(holding="tenant_bears"))])
        self.assertEqual(summary["count"], 2)
        self.assertGreater(summary["mean_reward"], 0.5)
        self.assertLess(summary["mean_reward"], 1.0)


if __name__ == "__main__":
    unittest.main()
