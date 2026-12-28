"""
F0-008: Offline verification tests.

Verifies that the demo mission works without network access.
Uses Python socket interception as a regression test.

LIMITATIONS:
- This is NOT OS-level network isolation
- Python socket interception can be bypassed
- For true isolation, use network namespaces (Linux) or firewall rules

This test demonstrates the INTENT of offline operation, not bulletproof isolation.
"""

import socket

from sandiyudha.bootstrap import compose
from sandiyudha.config import Config
from sandiyudha.contracts.agent import AgentStatus


class NetworkBlocker:
    """
    Context manager that blocks Python socket operations.

    This is a BEST-EFFORT interception for testing.
    It does NOT provide true network isolation.
    """

    def __init__(self):
        self._original_socket = None
        self._calls_blocked = 0

    def _blocking_socket(self, *args, **kwargs):
        """Replacement socket that raises on creation."""
        self._calls_blocked += 1
        raise OSError("Network access blocked by test")

    def __enter__(self):
        self._original_socket = socket.socket
        socket.socket = self._blocking_socket
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        socket.socket = self._original_socket
        return False

    @property
    def calls_blocked(self) -> int:
        """Number of socket creation attempts blocked."""
        return self._calls_blocked


class TestOfflineOperation:
    """
    Tests for F0-008: Actual offline verification.

    Verifies demo mission works with network access blocked.
    """

    def test_demo_mission_no_network_calls(self):
        """
        Demo mission completes without network access.

        This test blocks Python socket creation and verifies
        the demo mission still completes successfully.

        MECHANISM: Python socket.socket interception
        LIMITATIONS: Does not block native code network calls
        """
        config = Config.load()
        app = compose(config)

        with NetworkBlocker() as blocker:
            outcome = app.mission_service.execute(
                goal="Offline test mission",
                agent_id="demo.echo",
                input_data={"text": "This should work offline"},
            )

            # Mission should succeed
            assert outcome.result.status == AgentStatus.SUCCEEDED
            assert outcome.is_success is True

            # Mock model should have been used
            assert outcome.result.output["model_is_mock"] is True

        # No network calls should have been blocked
        # (meaning no network calls were attempted)
        assert blocker.calls_blocked == 0, f"Network calls were attempted: {blocker.calls_blocked}"

    def test_offline_tool_invocation(self):
        """Tool invocation works offline."""
        config = Config.load()
        app = compose(config)

        with NetworkBlocker() as blocker:
            outcome = app.mission_service.execute(
                goal="Offline tool test",
                agent_id="demo.echo",
                input_data={"text": "Test text for char count"},
            )

            assert outcome.result.status == AgentStatus.SUCCEEDED
            assert outcome.result.output["tool_called"] is True
            assert outcome.result.output["char_count"] == 24  # "Test text for char count"

        assert blocker.calls_blocked == 0

    def test_mock_model_no_network(self):
        """Mock model adapter doesn't use network."""
        from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
        from sandiyudha.contracts.privacy import Classification
        from sandiyudha.gateway.mock import MockModelAdapter

        adapter = MockModelAdapter()
        request = ModelRequest(
            model_alias="mock",
            messages=[Message(role=MessageRole.USER, content="Hello")],
            purpose="test",
            classification=Classification.INTERNAL,
        )

        with NetworkBlocker() as blocker:
            response = adapter.generate(request)

            assert response.is_mock is True
            assert response.content

        assert blocker.calls_blocked == 0


class TestOfflineDocumentation:
    """
    Documents offline testing limitations.

    These tests exist to document what was tested and what limitations exist.
    """

    def test_offline_verification_mechanism(self):
        """
        Documents the offline verification mechanism.

        MECHANISM:
        - Python socket.socket is replaced with a blocking function
        - Any attempt to create a socket raises OSError
        - If demo completes without error, no sockets were created

        EXACT COMMANDS to run this test:
        ```
        # From worktree root:
        .\\.venv\\Scripts\\python.exe -m pytest tests/integration/test_offline.py -v

        # Or with uv:
        uv run pytest tests/integration/test_offline.py -v
        ```

        LIMITATIONS:
        - Only intercepts Python socket module
        - Does not block native code (C extensions, FFI)
        - Does not block subprocess network calls
        - Not equivalent to OS-level network isolation
        - For true isolation on Linux, use:
          `unshare --net pytest tests/integration/test_offline.py`
        """
        # This test exists for documentation purposes
        assert True

    def test_os_isolation_not_implemented(self):
        """
        Documents that OS-level isolation is not implemented.

        True OS-level network isolation would require:
        - Linux: network namespaces (unshare --net)
        - Windows: Windows Firewall rules or containers
        - macOS: pfctl firewall rules or containers

        This is beyond F0 scope but documented for F1+.
        """
        # This test exists for documentation purposes
        assert True
