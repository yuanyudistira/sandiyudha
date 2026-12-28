"""
Synthetic test fixtures.

Contains only synthetic data for testing. No real credentials or sensitive data.
"""

# Synthetic input for demo mission
SYNTHETIC_INPUT = {
    "text": "Hello from SandiYudha F0! This is a synthetic test message for the demo agent.",
    "metadata": {
        "source": "test_fixture",
        "synthetic": True,
    },
}

# Secret canary for testing secret leakage
# This string should NEVER appear in logs, audit events, or status output
SECRET_CANARY = "CANARY_SECRET_DO_NOT_LOG_xyz789"  # noqa: S105

# Invalid inputs for negative testing
INVALID_INPUTS = {
    "empty": {},
    "wrong_type": {"text": 12345},
    "none_value": {"text": None},
}

# Test agent IDs
TEST_AGENTS = {
    "valid": "demo.echo",
    "unknown": "unknown.agent",
    "invalid_format": "INVALID-AGENT-ID!",
}

# Test model aliases
TEST_MODELS = {
    "valid": "mock",
    "external": "gpt-4",
    "unknown": "nonexistent-model",
}

# Test capabilities
TEST_CAPABILITIES = {
    "valid": "tool:char_count",
    "unauthorized": "tool:file_read",
    "unknown": "tool:nonexistent",
}
