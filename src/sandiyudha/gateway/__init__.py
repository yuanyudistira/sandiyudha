"""
SandiYudha Gateway Package.

AI Model Gateway pillar implementing policy-aware model access
and privacy gate integration.

F1B2: Adds reversible privacy scope lifecycle and restoration authorization.
"""

from sandiyudha.gateway.mock import MockModelAdapter
from sandiyudha.gateway.model import ModelDenied, ModelGatewayFacade
from sandiyudha.gateway.privacy import MockPrivacyGate, PrivacyDenied
from sandiyudha.gateway.privacy_scope import ReversiblePrivacyScope, ScopeLifecycleError
from sandiyudha.gateway.restoration_gate import RestorationGate

__all__ = [
    "MockModelAdapter",
    "MockPrivacyGate",
    "ModelDenied",
    "ModelGatewayFacade",
    "PrivacyDenied",
    "RestorationGate",
    "ReversiblePrivacyScope",
    "ScopeLifecycleError",
]
