"""
Demo agent manifest.

Declares the demo.echo agent's identity and capabilities.
Trust level is BUILTIN (assigned by host).
"""

from sandiyudha.contracts.agent import AgentManifest, Capability, TrustLevel

# Capability for character counting tool
CHAR_COUNT_CAPABILITY = Capability(
    id="tool:char_count",
    name="Character Count",
    description="Count characters and words in text",
    risk_level="LOW",
)

# Demo agent manifest
DEMO_MANIFEST = AgentManifest(
    id="demo.echo",
    version="0.1.0",
    name="Demo Echo Agent",
    description=(
        "A synthetic reference agent that echoes input through the mock model "
        "and optionally calls the char_count tool. For testing and development only."
    ),
    capabilities=[CHAR_COUNT_CAPABILITY],
    trust_level=TrustLevel.BUILTIN,
    requested_permissions=[],
)
