"""
Status projection for CLI output.

Formats mission and run status for user display.
Never includes sensitive data in output.
"""

from __future__ import annotations

from sandiyudha.contracts.agent import AgentResult, AgentStatus
from sandiyudha.contracts.mission import Mission, MissionStatus


class StatusProjector:
    """
    Projects mission and run status for CLI display.

    Formats status information for user consumption.
    Never includes raw payloads or sensitive data.
    """

    def __init__(self, mode: str = "mock"):
        """
        Initialize the status projector.

        Args:
            mode: Operating mode (always "mock" in F0).
        """
        self._mode = mode

    def format_mission_status(self, mission: Mission) -> str:
        """
        Format mission status for display.

        Args:
            mission: The mission.

        Returns:
            Formatted status string.
        """
        status_symbol = self._get_status_symbol(mission.status)
        lines = [
            f"Mission: {mission.mission_id[:12]}...",
            f"Status:  {status_symbol} {mission.status.value}",
            f"Goal:    {self._truncate(mission.goal, 60)}",
            f"Mode:    {self._mode}",
        ]

        if mission.tasks:
            lines.append(f"Tasks:   {len(mission.tasks)}")

        return "\n".join(lines)

    def format_run_result(self, result: AgentResult) -> str:
        """
        Format agent run result for display.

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
            # Show output summary without sensitive data
            output_summary = self._summarize_output(result.output)
            lines.append(f"Output:  {output_summary}")

        if result.error_message:
            # Show error (already sanitized by contract)
            lines.append(f"Error:   {result.error_message}")

        lines.append(f"Mode:    {self._mode}")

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

    def _truncate(self, text: str, max_len: int) -> str:
        """Truncate text with ellipsis."""
        if len(text) <= max_len:
            return text
        return text[: max_len - 3] + "..."

    def _summarize_output(self, output: dict) -> str:
        """Summarize output dict without sensitive data."""
        if not output:
            return "(empty)"

        # Just show keys and value types
        summary_parts = []
        for key, value in output.items():
            if isinstance(value, (str, int, float, bool)):
                # Show simple values
                val_str = str(value)
                if len(val_str) > 30:
                    val_str = val_str[:27] + "..."
                summary_parts.append(f"{key}={val_str}")
            else:
                # Show type for complex values
                summary_parts.append(f"{key}=<{type(value).__name__}>")

        return ", ".join(summary_parts[:3])
