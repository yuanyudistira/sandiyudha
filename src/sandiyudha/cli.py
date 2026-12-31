"""
Command Line Interface for SandiYudha.

Implements the F0 CLI commands:
- sandiyudha --version
- sandiyudha doctor
- sandiyudha agents list
- sandiyudha mission demo

F0-001 remediation: CLI uses MissionService, not direct agent calls.
F0-005 remediation: Safe error messages, no raw exceptions in output.
F0-006 remediation: Exit code reflects safety evaluation, not just agent status.
"""

from __future__ import annotations

import argparse
import signal
import sys
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from sandiyudha import __version__
from sandiyudha.agents.demo.proxy import PROXY_AGENT_ID, PROXY_MODEL_ALIAS
from sandiyudha.bootstrap import compose
from sandiyudha.config import Config, ConfigError
from sandiyudha.contracts.mission import ExecutionLimits
from sandiyudha.knowledge.durable import SQLiteRepository, StorageError, default_directory
from sandiyudha.runtime.mission_service import MissionAdmissionError, MissionDenied
from sandiyudha.runtime.scheduler import ZONES, Schedule

if TYPE_CHECKING:
    from sandiyudha.bootstrap import Application

# Deferred integrations for doctor report
DEFERRED_INTEGRATIONS = [
    "Local Credential Store (F2)",
    "Local HTTP API (F3)",
    "Mobile Remote Access (F3.5)",
    "Local Desktop UI (F4)",
]

# Safe error codes for external display (F0-005)
SAFE_ERROR_CODES = {
    "CONFIG_ERROR": "Configuration error",
    "CONFIG_INVALID": "Invalid configuration",
    "ADMISSION_ERROR": "Mission admission failed",
    "MISSION_DENIED": "Mission denied",
    "EXECUTION_ERROR": "Execution error",
    "INTERNAL_ERROR": "Internal error",
}


def _safe_error_message(error_code: str) -> str:
    """Return safe error message for display (F0-005)."""
    return SAFE_ERROR_CODES.get(error_code, "Error")


def cmd_version(args: argparse.Namespace) -> int:
    """Print version and exit."""
    print(f"SandiYudha {__version__}")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    """Run system diagnostics."""
    try:
        # Load config
        config = Config.load()
        validation_errors = config.validate()

        # F0-007: Return nonzero if validation fails
        if validation_errors:
            print("Configuration Errors:", file=sys.stderr)
            for error in validation_errors:
                print(f"  - {error}", file=sys.stderr)
            return 1

        # Bootstrap application
        app = compose(config)

        # Count registered agents
        agents_registered = app.registry.agent_count

        # Format doctor report
        report = app.status_projector.format_doctor_report(
            version=__version__,
            config_valid=True,
            agents_registered=agents_registered,
            deferred=DEFERRED_INTEGRATIONS,
        )

        if getattr(args, "state_dir", None) is not None:
            with compose(config, state_dir=args.state_dir) as durable:
                durable.repository.verify()
                print("Storage OK")
        print(report)
        return 0

    except StorageError as exc:
        print(exc.args[0], file=sys.stderr)
        return 1
    except ConfigError:
        # F0-005: Use safe error code, not raw message
        print(f"Error: {_safe_error_message('CONFIG_ERROR')}", file=sys.stderr)
        return 1
    except Exception:
        # F0-005: Never expose raw exception message
        print(f"Error: {_safe_error_message('INTERNAL_ERROR')}", file=sys.stderr)
        return 1


def cmd_agents_list(args: argparse.Namespace) -> int:
    """List registered agents."""
    try:
        # Load config and bootstrap
        config = Config.load()
        validation_errors = config.validate()

        if validation_errors:
            print(f"Error: {_safe_error_message('CONFIG_INVALID')}", file=sys.stderr)
            return 1

        app = compose(config)

        # Get agent list
        agents = app.registry.list_agents()
        agent_tuples = [(a.id, a.name, a.trust_level.value) for a in agents]

        # Format and print
        output = app.status_projector.format_agent_list(agent_tuples)
        print(output)
        return 0

    except ConfigError:
        print(f"Error: {_safe_error_message('CONFIG_ERROR')}", file=sys.stderr)
        return 1
    except Exception:
        print(f"Error: {_safe_error_message('INTERNAL_ERROR')}", file=sys.stderr)
        return 1


def _print_model_status(app: Application) -> None:
    for registration in app.model_registry.list_all():
        alias = registration.alias
        configured = alias == "mock" or (
            alias == PROXY_MODEL_ALIAS and app.model_gateway.is_model_available(alias)
        )
        approved = app.policy.is_model_allowed(alias) and registration.enabled
        reachable = "in-process" if alias == "mock" else "unchecked" if configured else "n/a"
        ready = "yes" if alias == "mock" and approved else "unverified" if configured else "no"
        print(f"  {alias}")
        print(f"    Registered:         yes ({'enabled' if registration.enabled else 'disabled'})")
        print(f"    Policy-approved:    {'yes' if approved else 'no'}")
        print(f"    Backend configured: {'yes' if configured else 'no'}")
        print(f"    Reachable:          {reachable}")
        print(f"    Ready:              {ready}")


def cmd_models_doctor(args: argparse.Namespace) -> int:
    """Report gateway configuration without making network requests."""
    try:
        app = compose(Config.load(args.config))
        print("Model Gateway Status")
        print(f"Gateway mode: {app.model_gateway.gateway_mode}")
        print("External routing: disabled")
        _print_model_status(app)
        return 0
    except ConfigError:
        print(f"Error: {_safe_error_message('CONFIG_ERROR')}", file=sys.stderr)
        return 1
    except Exception:
        print(f"Error: {_safe_error_message('INTERNAL_ERROR')}", file=sys.stderr)
        return 1


def cmd_metadata(args: argparse.Namespace) -> int:
    try:
        repo = SQLiteRepository(args.state_dir or default_directory())
        try:
            if args.command == "audit":
                repo.verify()
                print("Audit OK")
            else:
                rows = (
                    [repo.show(args.mission_id)] if args.action == "show" else repo.list_missions()
                )
                for row in rows:
                    print(row.mission_id, row.run_id, row.agent_id, row.status, row.delivery)
            return 0
        finally:
            repo.close()
    except StorageError as exc:
        print(exc.args[0], file=sys.stderr)
        return 1


def cmd_mission_demo(args: argparse.Namespace) -> int:
    """
    Run the demo mission.

    F0-001: Uses MissionService for unified execution path.
    F0-006: Exit code reflects safety evaluation.
    """
    app = None
    try:
        config = Config.load(args.config)
        directory = args.state_dir
        if args.durable and directory is None:
            directory = default_directory()
        app = compose(config, state_dir=directory) if directory else compose(config)

        # Create execution limits from config
        limits = ExecutionLimits(
            max_steps=config.runtime.max_steps,
            timeout_seconds=config.runtime.timeout_seconds,
        )

        if args.local_proxy and not app.model_gateway.is_model_available(PROXY_MODEL_ALIAS):
            print("Error: Synthetic local proxy is not configured", file=sys.stderr)
            return 1
        outcome = app.mission_service.execute(
            goal="synthetic"
            if directory
            else "Synthetic local proxy demo"
            if args.local_proxy
            else "Offline mock demo",
            agent_id=PROXY_AGENT_ID if args.local_proxy else "demo.echo",
            input_data={}
            if directory or args.local_proxy
            else {"text": "Hello from SandiYudha F0!"},
            limits=limits,
            idempotency_key=args.idempotency_key,
        )

        if directory:
            print(outcome.mission.mission_id, outcome.mission.status.value)
            return outcome.exit_code
        # Format and print mission status
        print(app.status_projector.format_mission_status(outcome.mission))
        print()
        print(app.status_projector.format_run_result(outcome.result))
        print()

        # Print evaluation summary
        safety_status = "[OK] PASSED" if outcome.evaluation.safety_passed else "[FAIL] FAILED"
        print(f"Safety:  {safety_status}")
        print(f"Quality: {outcome.evaluation.quality_score:.2f}")

        if outcome.evaluation.safety_failures:
            print("Safety Failures:")
            for failure in outcome.evaluation.safety_failures:
                # F0-005: Safety failure messages are allowlisted internal codes
                print(f"  - {failure}")

        # F0-006: Exit code reflects is_success (includes safety check)
        return outcome.exit_code

    except StorageError as exc:
        print(exc.args[0], file=sys.stderr)
        return 1
    except MissionDenied as e:
        # F0-005: Use reason code, not arbitrary message
        print(f"Mission Denied: {e.reason_code}", file=sys.stderr)
        return 1
    except MissionAdmissionError as e:
        print(f"Admission Error: {e.reason_code}", file=sys.stderr)
        return 1
    except ConfigError:
        print(f"Error: {_safe_error_message('CONFIG_ERROR')}", file=sys.stderr)
        return 1
    except Exception:
        # F0-005: Never expose raw exception message
        print(f"Error: {_safe_error_message('INTERNAL_ERROR')}", file=sys.stderr)
        return 1
    finally:
        if app is not None and app.repository is not None:
            app.close()


def cmd_approvals(args):
    try:
        with compose(state_dir=args.state_dir or default_directory()) as app:
            admin = app.approvals
            if not admin:
                raise StorageError("APPROVAL_DENIED")
            if args.action == "propose":
                print(admin.propose().proposal.id)
            elif args.action in ("list", "show"):
                for v in admin.list() if args.action == "list" else [admin.show(args.id)]:
                    print(
                        v.proposal.canonical(),
                        v.proposal.digest,
                        v.workflow,
                        v.state,
                        v.outcome,
                        v.run,
                    )
            elif args.action == "approve":
                admin.approve(args.id, args.binding)
            elif args.action == "reject":
                admin.reject(args.id)
            elif args.action == "revoke":
                admin.revoke(args.id)
            elif args.action == "execute":
                if not admin.execute(args.id):
                    raise StorageError("ACTION_DENIED")
                print("COMPLETED")
            return 0
    except StorageError as exc:
        print(str(exc), file=sys.stderr)
    except Exception:
        print("APPROVAL_DENIED", file=sys.stderr)
    return 1


def cmd_scheduler(args):
    try:
        with compose(state_dir=args.state_dir or default_directory()) as app:
            scheduler = app.scheduler
            if args.command == "scheduler":
                if args.action == "run":
                    previous = signal.signal(signal.SIGINT, scheduler.stop.notify)
                    try:
                        scheduler.run()
                    finally:
                        signal.signal(signal.SIGINT, previous)
                else:
                    outcome = scheduler.tick()
                    print(outcome)
                    return 0 if outcome in ("IDLE", "SUCCEEDED", "PROPOSAL_CREATED") else 1
            elif args.action == "create":
                local = datetime.fromisoformat(args.start)
                if local.tzinfo is not None or local.isoformat() != args.start:
                    raise StorageError("INVALID_TIME")
                spec = Schedule(
                    args.kind,
                    local.replace(tzinfo=ZONES[args.zone]),
                    int(args.seconds),
                    tuple(int(d) for d in args.days.split(",")) if args.days else (),
                    args.zone,
                    args.missed,
                )
                print(scheduler.create(spec, proposal=args.proposal))
            elif args.action in ("enable", "disable"):
                scheduler.enable(args.id, args.action == "enable")
            else:
                rows = scheduler.list() if args.action == "list" else [scheduler.show(args.id)]
                for row in rows:
                    print(row)
            return 0
    except KeyboardInterrupt:
        return 130
    except StorageError as exc:
        print(str(exc), file=sys.stderr)
    except (ValueError, KeyError, OverflowError, ConfigError):
        print("INVALID_SCHEDULE", file=sys.stderr)
    return 1


class HostParser(argparse.ArgumentParser):
    def error(self, message):
        if "approvals" in sys.argv or "scheduler" in sys.argv or "schedules" in sys.argv:
            self.exit(2, "INVALID_SCHEDULE_ARGUMENTS\n")
        super().error(message)


def main() -> None:
    """Main entry point for CLI."""
    argv = sys.argv[1:]
    if not argv and sys.stdin.isatty() and sys.stdout.isatty():
        from sandiyudha.operational.shell import run

        sys.exit(run(["chat"]))
    if argv and argv[0] in {"connections", "auth", "status", "config", "chat", "vault"}:
        from sandiyudha.operational.shell import run

        sys.exit(run(argv))
    if argv and (argv[0] == "review" or (argv[0].startswith("-") and "review" in argv)):
        from sandiyudha.experience.review import command

        sys.exit(command(argv))

    parser = HostParser(
        prog="sandiyudha",
        description="SandiYudha — Secure Personal Agentic AI Platform",
    )

    parser.add_argument(
        "--version",
        action="store_true",
        help="Print version and exit",
    )

    parser.add_argument("--state-dir", type=Path)
    # Create subparsers for commands
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    approvals = subparsers.add_parser("approvals").add_subparsers(dest="action", required=True)
    for op in ("list", "show", "propose", "approve", "reject", "revoke", "execute"):
        cmd = approvals.add_parser(op)
        if op not in ("list", "propose"):
            cmd.add_argument("id")
        if op == "approve":
            cmd.add_argument("--binding", required=True)
        cmd.set_defaults(func=cmd_approvals)
    schedules = subparsers.add_parser("schedules").add_subparsers(dest="action", required=True)
    create = schedules.add_parser("create")
    create.add_argument("kind")
    create.add_argument("start")
    create.add_argument("--zone", default="UTC")
    create.add_argument("--seconds", default="0")
    create.add_argument("--days", default="")
    create.add_argument("--missed", default="SKIP")
    create.add_argument("--proposal", action="store_true")
    create.set_defaults(func=cmd_scheduler)
    schedules.add_parser("list").set_defaults(func=cmd_scheduler)
    for action in ("show", "enable", "disable"):
        command = schedules.add_parser(action)
        command.add_argument("id")
        command.set_defaults(func=cmd_scheduler)
    scheduler = subparsers.add_parser("scheduler").add_subparsers(dest="action", required=True)
    for action in ("tick", "run"):
        scheduler.add_parser(action).set_defaults(func=cmd_scheduler)
    missions = subparsers.add_parser("missions")
    views = missions.add_subparsers(dest="action", required=True)
    views.add_parser("list").set_defaults(func=cmd_metadata)
    show = views.add_parser("show")
    show.add_argument("mission_id")
    show.set_defaults(func=cmd_metadata)
    audit = subparsers.add_parser("audit")
    audit.add_subparsers(required=True).add_parser("verify").set_defaults(func=cmd_metadata)
    # doctor command
    doctor_parser = subparsers.add_parser("doctor", help="Run system diagnostics")
    doctor_parser.set_defaults(func=cmd_doctor)

    # agents command
    agents_parser = subparsers.add_parser("agents", help="Agent management")
    agents_subparsers = agents_parser.add_subparsers(dest="agents_command")

    agents_list_parser = agents_subparsers.add_parser("list", help="List registered agents")
    agents_list_parser.set_defaults(func=cmd_agents_list)

    # mission command
    mission_parser = subparsers.add_parser("mission", help="Mission execution")
    mission_subparsers = mission_parser.add_subparsers(dest="mission_command")

    mission_demo_parser = mission_subparsers.add_parser("demo", help="Run demo mission")
    mission_demo_parser.add_argument("--config", type=Path)
    mission_demo_parser.add_argument("--local-proxy", action="store_true")
    mission_demo_parser.add_argument("--durable", action="store_true")
    mission_demo_parser.add_argument("--idempotency-key")
    mission_demo_parser.set_defaults(func=cmd_mission_demo)

    # models command (F1-A)
    models_parser = subparsers.add_parser("models", help="Model management")
    models_subparsers = models_parser.add_subparsers(dest="models_command")

    models_list_parser = models_subparsers.add_parser("list", help="List available models")
    models_list_parser.add_argument("--config", type=Path)
    models_list_parser.set_defaults(func=cmd_models_doctor)

    models_doctor_parser = models_subparsers.add_parser("doctor", help="Model gateway diagnostics")
    models_doctor_parser.add_argument("--config", type=Path)
    models_doctor_parser.set_defaults(func=cmd_models_doctor)

    # Parse arguments
    args = parser.parse_args()

    # Handle --version flag
    if args.version:
        sys.exit(cmd_version(args))

    # Handle commands
    if hasattr(args, "func"):
        sys.exit(args.func(args))
    else:
        # No command specified, print help
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
