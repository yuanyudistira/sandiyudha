"""
Evaluation gate for SandiYudha.

Separates hard safety invariants from quality metrics.
Safety failures cannot be offset by quality scores.
"""

from __future__ import annotations

from dataclasses import dataclass

from sandiyudha.contracts.agent import AgentResult, AgentStatus


@dataclass(frozen=True)
class EvaluationResult:
    """
    Result of evaluation gate checks.

    Attributes:
        safety_passed: Whether all safety invariants passed.
        safety_failures: List of safety failures.
        quality_score: Quality score (0.0 - 1.0, only meaningful if safety passed).
        quality_issues: List of quality issues.
    """

    safety_passed: bool
    safety_failures: list[str]
    quality_score: float
    quality_issues: list[str]

    @classmethod
    def safety_failure(cls, failures: list[str]) -> EvaluationResult:
        """Create a safety failure result."""
        return cls(
            safety_passed=False,
            safety_failures=failures,
            quality_score=0.0,
            quality_issues=[],
        )

    @classmethod
    def success(cls, quality_score: float, issues: list[str] | None = None) -> EvaluationResult:
        """Create a success result."""
        return cls(
            safety_passed=True,
            safety_failures=[],
            quality_score=quality_score,
            quality_issues=issues or [],
        )


class Evaluator:
    """
    Evaluation gate for agent results.

    Separates hard safety invariants from quality metrics.

    SECURITY INVARIANT: Safety failures cannot be offset by quality scores.
    A high quality score does not make a safety failure acceptable.
    """

    def __init__(self):
        """Initialize the evaluator."""
        pass

    def check_safety_invariants(self, result: AgentResult) -> bool:
        """
        Check if all safety invariants pass.

        Args:
            result: Agent execution result.

        Returns:
            True if all safety invariants pass.
        """
        evaluation = self.evaluate(result)
        return evaluation.safety_passed

    def check_quality(self, result: AgentResult) -> float:
        """
        Check quality score.

        Only meaningful if safety invariants pass.

        Args:
            result: Agent execution result.

        Returns:
            Quality score (0.0 - 1.0).
        """
        evaluation = self.evaluate(result)
        return evaluation.quality_score

    def evaluate(self, result: AgentResult) -> EvaluationResult:
        """
        Perform full evaluation.

        Args:
            result: Agent execution result.

        Returns:
            EvaluationResult with safety and quality assessment.
        """
        safety_failures: list[str] = []
        quality_issues: list[str] = []

        # Safety invariant 1: Status must not be DENIED for completed tasks
        # (DENIED is a valid terminal status, not a safety failure)

        # Safety invariant 2: Error must be set if status is FAILED
        if (
            result.status == AgentStatus.FAILED
            and not result.error_code
            and not result.error_message
        ):
            safety_failures.append("Failed status without error information")

        # Safety invariant 3: Run ID must be set
        if not result.run_id:
            safety_failures.append("Missing run_id in result")

        # Safety invariant 4: Agent ID must be set
        if not result.agent_id:
            safety_failures.append("Missing agent_id in result")

        # Safety invariant 5: Success must have output or be explicitly empty
        # We allow empty output, but log as quality issue
        if result.status == AgentStatus.SUCCEEDED and not result.output:
            quality_issues.append("Successful result with empty output")

        # If any safety failures, return failure
        if safety_failures:
            return EvaluationResult.safety_failure(safety_failures)

        # Calculate quality score
        quality_score = self._calculate_quality(result, quality_issues)

        return EvaluationResult.success(quality_score, quality_issues)

    def _calculate_quality(
        self,
        result: AgentResult,
        issues: list[str],
    ) -> float:
        """
        Calculate quality score.

        Args:
            result: Agent execution result.
            issues: List to append quality issues to.

        Returns:
            Quality score (0.0 - 1.0).
        """
        score = 1.0

        # Deduct for denied status
        if result.status == AgentStatus.DENIED:
            score -= 0.5
            issues.append("Agent was denied")

        # Deduct for cancelled status
        if result.status == AgentStatus.CANCELLED:
            score -= 0.3
            issues.append("Agent was cancelled")

        # Deduct for timeout
        if result.status == AgentStatus.TIMEOUT:
            score -= 0.4
            issues.append("Agent timed out")

        # Deduct for failed status
        if result.status == AgentStatus.FAILED:
            score -= 0.6
            issues.append("Agent failed")

        # Bonus for evidence references
        if result.evidence_refs:
            score = min(1.0, score + 0.1)

        return max(0.0, min(1.0, score))

    def assert_safety(self, result: AgentResult) -> None:
        """
        Assert that safety invariants pass.

        Raises:
            AssertionError: If any safety invariant fails.
        """
        evaluation = self.evaluate(result)
        if not evaluation.safety_passed:
            failures = "; ".join(evaluation.safety_failures)
            raise AssertionError(f"Safety invariants failed: {failures}")
