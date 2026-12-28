"""
Status projection for CLI output.

Formats mission and run status for user display.
Never includes sensitive data in output.

F0-005 remediation: Separate diagnostic output from result presentation.
- Diagnostic status uses only metadata and safe codes
- Goals and arbitrary values not exposed in diagnostics
- Raw error messages not exposed through projections
"""

from __future__ import annotations

from sandiyudha.contracts.agent import AgentResult, AgentStatus
from sandiyudha.contracts.mission import Mission, MissionStatus


class StatusProjector:
    """
    Projects mission and run status for CLI display.

    Formats status information for user consumption.
    Never includes raw payloads or sensitive data.

    F0-005: Separates diagnostic metadata from authorized result presentation.
    """

    # F0-005: Maximum length for displayed text
    _MAX_DISPLAY_LENGTH = 60

    def __init__(self, mode: str = "mock"):
        """
        Initialize the status projector.

        Args:
            mode: Operating mode (always "mock" in F0).
        """
        self._mode = mode

    def _truncate(self, text: str, max_len: int) -> str:
        """Truncate text with ellipsis."""
        if not text:
            return ""
        if len(text) <= max_len:
            return text
        return text[: max_len - 3] + "..."

    def _safe_goal_summary(self, goal: str) -> str:
        """
        Create a safe summary of goal for display.

        F0-005: Truncate and sanitize goal text.
        """
        if not goal:
            return "(no goal)"
        # Truncate to safe length
        return self._truncate(goal, self._MAX_DISPLAY_LENGTH)

    def format_mission_status(self, mission: Mission) -> str:
        """
        Format mission status for display.

        F0-005: Goal is truncated, not exposed raw.

        Args:
            mission: The mission.

        Returns:
            Formatted status string.
        """
        status_symbol = self._get_status_symbol(mission.status)
        lines = [
            f"Mission: {mission.mission_id[:12]}...",
            f"Status:  {status_symbol} {mission.status.value}",
            f"Goal:    {self._safe_goal_summary(mission.goal)}",
            f"Mode:    {self._mode}",
        ]

        if mission.tasks:
            lines.append(f"Tasks:   {len(mission.tasks)}")

        return "\n".join(lines)

    def format_run_result(self, result: AgentResult) -> str:
        """
        Format agent run result for display.

        F0-005: Output summary uses safe value formatting.
        Error messages use safe codes only.

        Args:
            result: The agent result.

        Returns:
            Formatted result string.
        """
        status_symbol = self._get_agent_status_symbol(result.status)
        lines = [
            f"Run:     {result.run_id[:12]}...",
            f"Agent:   {result.agent_id}",
            f"Status:  {status_symbol} {result.status.value}",
        ]

        if result.duration_ms > 0:
            lines.append(f"Duration: {result.duration_ms}ms")

        if result.step_count > 0:
            lines.append(f"Steps:   {result.step_count}")

        if result.status == AgentStatus.SUCCEEDED and result.output:
            # F0-005: Show output summary with safe value formatting
            output_summary = self._summarize_output_safe(result.output)
            lines.append(f"Output:  {output_summary}")

        if result.error_code:
            # F0-005: Show error code (safe), not raw message
            lines.append(f"Error:   {result.error_code}")

        lines.append(f"Mode:    {self._mode}")

        return "\n".join(lines)

    def format_diagnostic_status(self, mission: Mission, result: AgentResult) -> str:
        """
        Format diagnostic status (metadata only).

        F0-005: Diagnostic output contains only metadata and safe codes.
        No goals, arguments, or raw error messages.

        Args:
            mission: The mission.
            result: The agent result.

        Returns:
            Formatted diagnostic string.
        """
        lines = [
            f"Mission ID: {mission.mission_id[:12]}...",
            f"Status:     {mission.status.value}",
            f"Agent:      {result.agent_id}",
            f"Run ID:     {result.run_id[:12]}...",
            f"Agent Status: {result.status.value}",
        ]

        if result.duration_ms > 0:
            lines.append(f"Duration:   {result.duration_ms}ms")

        if result.step_count > 0:
            lines.append(f"Steps:      {result.step_count}")

        if result.error_code:
            lines.append(f"Error Code: {result.error_code}")

        return "\n".join(lines)

    def format_doctor_report(
        self,
        version: str,
        config_valid: bool,
        agents_registered: int,
        deferred: list[str],
    ) -> str:
        """
        Format doctor report for display.

        Args:
            version: Application version.
            config_valid: Whether config is valid.
            agents_registered: Number of registered agents.
            deferred: List of deferred integrations.

        Returns:
            Formatted doctor report.
        """
        config_symbol = "[OK]" if config_valid else "[FAIL]"
        lines = [
            "SandiYudha System Status",
            "=" * 40,
            f"Version:    {version}",
            f"Mode:       {self._mode}",
            f"Config:     {config_symbol} {'Valid' if config_valid else 'Invalid'}",
            f"Agents:     {agents_registered} registered",
            "",
            "Deferred Integrations:",
        ]

        for item in deferred:
            lines.append(f"  - {item}")

        return "\n".join(lines)

    def format_agent_list(self, agents: list[tuple[str, str, str]]) -> str:
        """
        Format agent list for display.

        Args:
            agents: List of (id, name, trust_level) tuples.

        Returns:
            Formatted agent list.
        """
        if not agents:
            return "No agents registered."

        lines = [
            "Registered Agents",
            "=" * 40,
        ]

        for agent_id, name, trust_level in agents:
            lines.append(f"  {agent_id}")
            lines.append(f"    Name:  {name}")
            lines.append(f"    Trust: {trust_level}")
            lines.append("")

        return "\n".join(lines)

    def _get_status_symbol(self, status: MissionStatus) -> str:
        """Get symbol for mission status (ASCII for Windows compatibility)."""
        symbols = {
            MissionStatus.CREATED: "o",
            MissionStatus.RUNNING: "-",
            MissionStatus.SUCCEEDED: "+",
            MissionStatus.FAILED: "x",
            MissionStatus.DENIED: "!",
            MissionStatus.CANCELLED: "~",
        }
        return symbols.get(status, "?")

    def _get_agent_status_symbol(self, status: AgentStatus) -> str:
        """Get symbol for agent status (ASCII for Windows compatibility)."""
        symbols = {
            AgentStatus.PENDING: "o",
            AgentStatus.RUNNING: "-",
            AgentStatus.SUCCEEDED: "+",
            AgentStatus.FAILED: "x",
            AgentStatus.DENIED: "!",
            AgentStatus.CANCELLED: "~",
            AgentStatus.TIMEOUT: "T",
        }
        return symbols.get(status, "?")

    def _summarize_output_safe(self, output: dict) -> str:
        """
        Summarize output dict without exposing sensitive data.

        F0-005: Only shows keys and safe value representations.
        No arbitrary string values exposed.
        """
        if not output:
            return "(empty)"

        # Just show keys and value types/safe summaries
        summary_parts = []
        for key in list(output.keys())[:3]:  # Limit to 3 keys
            value = output[key]
            if isinstance(value, (bool, int)):
                summary_parts.append(f"{key}={value}")
            elif isinstance(value, float):
                summary_parts.append(f"{key}={value:.2f}")
            elif isinstance(value, str):
                # F0-005: Do not expose arbitrary string values
                summary_parts.append(f"{key}=<str:{len(value)}>")
            else:
                # Show type for complex values
                summary_parts.append(f"{key}=<{type(value).__name__}>")

        if len(output) > 3:
            summary_parts.append(f"...+{len(output) - 3} more")

        return ", ".join(summary_parts)
