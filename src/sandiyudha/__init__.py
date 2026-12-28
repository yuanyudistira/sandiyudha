"""
SandiYudha — Secure Personal Agentic AI Platform.

Ready for the Mission.

A local-first, privacy-preserving, extensible personal agentic AI platform
that enables professionals to operate their own digital workforce.

License: Apache-2.0
"""

__version__ = "0.1.0"
__author__ = "SandiYudha Team"

# Public API exports
from sandiyudha.contracts.privacy import Classification

__all__ = [
    "Classification",
    "__author__",
    "__version__",
]
