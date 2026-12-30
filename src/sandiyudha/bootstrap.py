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
from sandiyudha.agents.demo.access import AccessAgent
from sandiyudha.agents.demo.protected_proxy import (
    PROTECTED_PROXY_AGENT_ID,
    PROTECTED_PROXY_MODEL_ALIAS,
    ProtectedSyntheticDemoAgent,
)
from sandiyudha.agents.demo.proxy import PROXY_AGENT_ID, PROXY_MODEL_ALIAS, LocalProxyDemoAgent
from sandiyudha.config import Config, ConfigError
from sandiyudha.contracts.agent import TrustLevel
from sandiyudha.contracts.approval import AGENT, CAP
from sandiyudha.experience.status import StatusProjector
from sandiyudha.gateway.adapters import LiteLLMProxyAdapter
from sandiyudha.gateway.mock import MockModelAdapter
from sandiyudha.gateway.model import ModelGatewayFacade
from sandiyudha.gateway.model_registry import ModelRegistry
from sandiyudha.gateway.privacy import MockPrivacyGate
from sandiyudha.gateway.privacy_adapter import (
    MockPrivacyAdapter,
    PrivacyAdapter,
    PrivacyAdapterConfigError,
    SandiRaksaTextPrivacyAdapter,
)
from sandiyudha.governance.approvals import ActionGate, ApprovalAdmin
from sandiyudha.governance.audit import AuditLog
from sandiyudha.governance.policy import Policy
from sandiyudha.integrations.tools import AgentTools, MockToolDispatcher
from sandiyudha.knowledge.durable import MissionRepository, SQLiteRepository
from sandiyudha.knowledge.state import InMemoryStateStore
from sandiyudha.observability.evaluation import Evaluator
from sandiyudha.runtime.mission_service import MissionService
from sandiyudha.runtime.registry import AgentRegistry
from sandiyudha.runtime.run_registry import ActiveRunRegistry
from sandiyudha.runtime.scheduler import Scheduler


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
    repository: MissionRepository | None = None
    scheduler: Scheduler | None = None
    approvals: ApprovalAdmin | None = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        if self.scheduler is not None:
            self.scheduler.shutdown()
        else:
            self.mission_service.begin_shutdown()
        if self.repository is not None:
            self.repository.close()


def compose(
    config: Config | None = None,
    *,
    local_sink=None,
    state_dir=None,
    clock=None,
    approval_clock=None,
    action_sink=None,
    repository: MissionRepository | None = None,
) -> Application:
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

    errors = config.validate()
    if errors:
        raise ConfigError(errors[0])

    proxy_enabled = (
        config.model.mode == "litellm" and config.model.default_alias == PROXY_MODEL_ALIAS
    )
    # F1B1-004: Protected proxy enabled when privacy mode is sandiraksa and litellm is configured
    protected_proxy_enabled = (
        config.model.mode == "litellm"
        and config.privacy.mode in ("sandiraksa", "reversible")
        and config.model.default_alias == PROXY_MODEL_ALIAS
    )
    permissions = (
        {
            "allowed_agents": {"demo.echo", PROXY_AGENT_ID}
            | ({PROTECTED_PROXY_AGENT_ID} if protected_proxy_enabled else set()),
            "allowed_models": {"mock", PROXY_MODEL_ALIAS}
            | ({PROTECTED_PROXY_MODEL_ALIAS} if protected_proxy_enabled else set()),
        }
        if proxy_enabled
        else None
    )

    reversible = config.privacy.mode == "reversible"
    if reversible:
        if not protected_proxy_enabled:
            raise ConfigError("INVALID_REVERSIBLE_PROFILE")
        permissions["allowed_capabilities"] = {
            "demo.echo": {"tool:char_count"},
            PROTECTED_PROXY_AGENT_ID: {"privacy:restore"},
        }
    access = (
        (state_dir is not None or isinstance(repository, SQLiteRepository))
        and config.privacy.mode == "mock"
        and config.model.mode == "mock"
    )
    if access:
        permissions = {
            "allowed_agents": {"demo.echo", AGENT},
            "allowed_capabilities": {"demo.echo": {"tool:char_count"}, AGENT: {CAP}},
        }
    # Governance layer
    policy = Policy(
        version=config.policy.version,
        deny_by_default=config.policy.deny_by_default,
        config=permissions,
    )
    audit_log = AuditLog(max_events=config.audit.max_events)

    # F0-002/F0-003: Shared run registry for authorization and budget
    run_registry = ActiveRunRegistry()

    # F1-A: Model registry for alias management
    model_registry = ModelRegistry(allow_cloud=False)  # Cloud disabled in F1-A

    # Gateway layer
    privacy_gate = MockPrivacyGate(policy_version=config.privacy.mode)
    mock_model = MockModelAdapter()

    # F1-B: Create privacy adapter based on config
    privacy_adapter: PrivacyAdapter
    if config.privacy.mode in ("sandiraksa", "reversible"):
        try:
            privacy_adapter = SandiRaksaTextPrivacyAdapter(
                policy_id=config.privacy.sandiraksa.policy_id,
                policy_version=config.privacy.sandiraksa.policy_version,
                # Map config required_detectors to adapter required_recognizers
                required_recognizers=config.privacy.sandiraksa.required_detectors,
                max_input_bytes=config.privacy.sandiraksa.max_input_bytes,
                timeout_seconds=config.privacy.sandiraksa.timeout_seconds,
            )
        except PrivacyAdapterConfigError as e:
            raise ConfigError(e.error_code) from None
    else:
        privacy_adapter = MockPrivacyAdapter(policy_id=config.privacy.mode)

    litellm_adapter = (
        LiteLLMProxyAdapter(config.litellm.adapter_config()) if proxy_enabled else None
    )

    model_gateway = ModelGatewayFacade(
        policy=policy,
        privacy_gate=privacy_gate,
        mock_adapter=mock_model,
        audit_log=audit_log,
        run_registry=run_registry,
        model_registry=model_registry,  # F1-A
        litellm_adapter=litellm_adapter,  # F1-A
        default_mode=config.model.mode,  # F1-A
        privacy_adapter=privacy_adapter,
        privacy_mode=config.privacy.mode,
        expected_privacy_policy=config.privacy.sandiraksa
        if config.privacy.mode in ("sandiraksa", "reversible")
        else None,
    )

    # Runtime layer
    registry = AgentRegistry()
    tool_dispatcher = MockToolDispatcher(
        action_sink=action_sink,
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
        tool_dispatcher=AgentTools(tool_dispatcher),
    )
    registry.register(demo_agent, trust_level=TrustLevel.BUILTIN)
    if proxy_enabled:
        registry.register(LocalProxyDemoAgent(model_gateway), trust_level=TrustLevel.BUILTIN)
    # F1B1-004: Register protected proxy agent when sandiraksa and litellm enabled
    if protected_proxy_enabled:
        registry.register(
            ProtectedSyntheticDemoAgent(model_gateway), trust_level=TrustLevel.BUILTIN
        )

    # F0-001: MissionService is the single execution entry point
    if state_dir is not None:
        if repository is not None:
            raise ConfigError("AMBIGUOUS_STORAGE")
        repository = SQLiteRepository(state_dir)
    audit_log.repository = repository
    mission_service = MissionService(
        repository=repository,
        profile=config.privacy.mode,
        stop_notice=repository.journal.stopping
        if isinstance(repository, SQLiteRepository)
        else None,
        policy=policy,
        registry=registry,
        evaluator=evaluator,
        local_sink=local_sink if reversible else None,
        reversible_policy=config.privacy.sandiraksa if reversible else None,
        audit_log=audit_log,
        run_registry=run_registry,
    )

    approvals = None
    if access:
        agent = AccessAgent()
        registry.register(agent, trust_level=TrustLevel.BUILTIN)
        if approval_clock is not None:
            repository.approval_log.clock = approval_clock
        authority = object()
        gate = ActionGate(repository, mission_service, tool_dispatcher, agent, authority)
        repository.action_gate = tool_dispatcher.action_gate = gate
        approvals = ApprovalAdmin(gate, authority)
    return Application(
        approvals=approvals,
        scheduler=Scheduler(repository, mission_service, config.privacy.mode, clock)
        if isinstance(repository, SQLiteRepository)
        else None,
        repository=repository,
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


def compose_review() -> MissionService:
    """One local review command. Never load ambient model or persistence configuration."""
    from sandiyudha.agents.review.agent import ManualApprovalReviewAgent
    from sandiyudha.contracts.review import AGENT_ID, PROFILE
    from sandiyudha.runtime.review import ReviewAudit

    registry = AgentRegistry()
    registry.register(ManualApprovalReviewAgent(), trust_level=TrustLevel.BUILTIN)
    return MissionService(
        policy=Policy(
            config={
                "allowed_agents": {AGENT_ID},
                "allowed_models": set(),
                "allowed_capabilities": {AGENT_ID: set()},
            }
        ),
        registry=registry,
        evaluator=Evaluator(),
        audit_log=ReviewAudit(max_events=32),
        run_registry=ActiveRunRegistry(),
        profile=PROFILE,
    )
