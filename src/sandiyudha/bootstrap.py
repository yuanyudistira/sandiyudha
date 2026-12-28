"""
Composition root for SandiYudha.

Wires all dependencies together. Single source of truth for object graph.

F0-001: MissionService is the only execution entry point.
F0-002/F0-003: ActiveRunRegistry provides shared budget and authorization.
F1-A: Supports mock and litellm model gateway modes.
"""

from __future__ import annotations

from dataclasses import dataclass

from sandiyudha.agents.demo import DemoEchoAgent
from sandiyudha.config import Config
from sandiyudha.experience.status import StatusProjector
from sandiyudha.gateway.mock import MockModelAdapter
from sandiyudha.gateway.model import ModelGatewayFacade
from sandiyudha.gateway.model_registry import ModelRegistry
from sandiyudha.gateway.privacy import MockPrivacyGate
from sandiyudha.governance.audit import AuditLog
from sandiyudha.governance.policy import Policy
from sandiyudha.integrations.tools import MockToolDispatcher
from sandiyudha.knowledge.state import InMemoryStateStore
from sandiyudha.observability.evaluation import Evaluator
from sandiyudha.runtime.mission_service import MissionService
from sandiyudha.runtime.registry import AgentRegistry
from sandiyudha.runtime.run_registry import ActiveRunRegistry


@dataclass
class Application:
    """
    Container for all application components.

    Created by compose() with proper dependency wiring.
    """

    config: Config
    policy: Policy
    audit_log: AuditLog
    privacy_gate: MockPrivacyGate
    mock_model: MockModelAdapter
    model_gateway: ModelGatewayFacade
    model_registry: ModelRegistry  # F1-A
    registry: AgentRegistry
    tool_dispatcher: MockToolDispatcher
    state_store: InMemoryStateStore
    evaluator: Evaluator
    run_registry: ActiveRunRegistry
    mission_service: MissionService
    status_projector: StatusProjector


def compose(config: Config | None = None) -> Application:
    """
    Wire all dependencies and return the application.

    F0-001: MissionService is the single execution entry point.
    F0-002/F0-003: ActiveRunRegistry shared by MissionService, gateway, and tools.
    F1-A: Supports mock and litellm model gateway modes.

    Args:
        config: Configuration to use. If None, loads defaults.

    Returns:
        Fully wired Application instance.
    """
    # Load config if not provided
    if config is None:
        config = Config.load()

    # Governance layer
    policy = Policy(
        version=config.policy.version,
        deny_by_default=config.policy.deny_by_default,
    )
    audit_log = AuditLog(max_events=config.audit.max_events)

    # F0-002/F0-003: Shared run registry for authorization and budget
    run_registry = ActiveRunRegistry()

    # F1-A: Model registry for alias management
    model_registry = ModelRegistry(allow_cloud=False)  # Cloud disabled in F1-A

    # Gateway layer
    privacy_gate = MockPrivacyGate(policy_version=config.privacy.mode)
    mock_model = MockModelAdapter()

    # F1-A: Create LiteLLM adapter if configured
    litellm_adapter = None
    if config.model.mode == "litellm":
        from sandiyudha.gateway.adapters import LiteLLMConfig as AdapterLiteLLMConfig
        from sandiyudha.gateway.adapters import LiteLLMProxyAdapter

        adapter_config = AdapterLiteLLMConfig(
            base_url=config.litellm.base_url,
            timeout_seconds=config.litellm.timeout_seconds,
            api_key=config.litellm.api_key,
            external_fallback=config.litellm.external_fallback,
            max_response_size=config.litellm.max_response_size,
        )
        litellm_adapter = LiteLLMProxyAdapter(adapter_config)

    model_gateway = ModelGatewayFacade(
        policy=policy,
        privacy_gate=privacy_gate,
        mock_adapter=mock_model,
        audit_log=audit_log,
        run_registry=run_registry,
        model_registry=model_registry,  # F1-A
        litellm_adapter=litellm_adapter,  # F1-A
        default_mode=config.model.mode,  # F1-A
    )

    # Runtime layer
    registry = AgentRegistry()
    tool_dispatcher = MockToolDispatcher(
        policy=policy,
        audit_log=audit_log,
        run_registry=run_registry,
    )
    state_store = InMemoryStateStore()
    evaluator = Evaluator()

    # Experience layer
    status_projector = StatusProjector(mode=config.mode)

    # Register built-in agents
    demo_agent = DemoEchoAgent(
        model_gateway=model_gateway,
        tool_dispatcher=tool_dispatcher,
    )
    registry.register(demo_agent)

    # F0-001: MissionService is the single execution entry point
    mission_service = MissionService(
        policy=policy,
        registry=registry,
        evaluator=evaluator,
        audit_log=audit_log,
        run_registry=run_registry,
    )

    return Application(
        config=config,
        policy=policy,
        audit_log=audit_log,
        privacy_gate=privacy_gate,
        mock_model=mock_model,
        model_gateway=model_gateway,
        model_registry=model_registry,  # F1-A
        registry=registry,
        tool_dispatcher=tool_dispatcher,
        state_store=state_store,
        evaluator=evaluator,
        run_registry=run_registry,
        mission_service=mission_service,
        status_projector=status_projector,
    )
