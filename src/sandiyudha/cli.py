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
import sys

from sandiyudha import __version__
from sandiyudha.bootstrap import compose
from sandiyudha.config import Config, ConfigError
from sandiyudha.contracts.mission import ExecutionLimits
from sandiyudha.runtime.mission_service import MissionAdmissionError, MissionDenied

# Deferred integrations for doctor report
DEFERRED_INTEGRATIONS = [
    "LiteLLM Proxy (F1)",
    "SandiRaksa Privacy SDK (F1)",
    "SQLite State Store (F2)",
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

        print(report)
        return 0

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


def cmd_mission_demo(args: argparse.Namespace) -> int:
    """
    Run the demo mission.

    F0-001: Uses MissionService for unified execution path.
    F0-006: Exit code reflects safety evaluation.
    """
    try:
        # Load config and bootstrap
        config = Config.load()
        validation_errors = config.validate()

        if validation_errors:
            print(f"Error: {_safe_error_message('CONFIG_INVALID')}", file=sys.stderr)
            return 1

        app = compose(config)

        # Create execution limits from config
        limits = ExecutionLimits(
            max_steps=config.runtime.max_steps,
            timeout_seconds=config.runtime.timeout_seconds,
        )

        # F0-001: Execute through MissionService, not direct agent call
        # Input data (synthetic only)
        input_data = {"text": "Hello from SandiYudha F0! This is a synthetic test message."}

        outcome = app.mission_service.execute(
            goal="Demo mission: echo synthetic input through mock model",
            agent_id="demo.echo",
            input_data=input_data,
            limits=limits,
        )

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


def main() -> None:
    """Main entry point for CLI."""
    parser = argparse.ArgumentParser(
        prog="sandiyudha",
        description="SandiYudha — Secure Personal Agentic AI Platform",
    )

    parser.add_argument(
        "--version",
        action="store_true",
        help="Print version and exit",
    )

    # Create subparsers for commands
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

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
    mission_demo_parser.set_defaults(func=cmd_mission_demo)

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
