"""
Command Line Interface for SandiYudha.

Implements the F0 CLI commands:
- sandiyudha --version
- sandiyudha doctor
- sandiyudha agents list
- sandiyudha mission demo
"""

from __future__ import annotations

import argparse
import sys

from sandiyudha import __version__
from sandiyudha.bootstrap import compose
from sandiyudha.config import Config, ConfigError
from sandiyudha.contracts.agent import AgentStatus
from sandiyudha.contracts.mission import ExecutionLimits, Mission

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


def cmd_version(args: argparse.Namespace) -> int:
    """Print version and exit."""
    print(f"SandiYudha {__version__}")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    """Run system diagnostics."""
    try:
        # Load config
        config = Config.load()
        config_valid = len(config.validate()) == 0

        # Bootstrap application
        app = compose(config)

        # Count registered agents
        agents_registered = app.registry.agent_count

        # Format doctor report
        report = app.status_projector.format_doctor_report(
            version=__version__,
            config_valid=config_valid,
            agents_registered=agents_registered,
            deferred=DEFERRED_INTEGRATIONS,
        )

        print(report)
        return 0

    except ConfigError as e:
        print(f"Configuration Error: {e.message}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Error: {type(e).__name__}: {e}", file=sys.stderr)
        return 1


def cmd_agents_list(args: argparse.Namespace) -> int:
    """List registered agents."""
    try:
        # Load config and bootstrap
        config = Config.load()
        app = compose(config)

        # Get agent list
        agents = app.registry.list_agents()
        agent_tuples = [(a.id, a.name, a.trust_level.value) for a in agents]

        # Format and print
        output = app.status_projector.format_agent_list(agent_tuples)
        print(output)
        return 0

    except ConfigError as e:
        print(f"Configuration Error: {e.message}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Error: {type(e).__name__}: {e}", file=sys.stderr)
        return 1


def cmd_mission_demo(args: argparse.Namespace) -> int:
    """Run the demo mission."""
    try:
        # Load config and bootstrap
        config = Config.load()
        app = compose(config)

        # Create mission
        mission = Mission(goal="Demo mission: echo synthetic input through mock model")

        # Log mission creation
        app.audit_log.log_mission_created(mission.mission_id, app.policy.version)

        # Transition to running
        if not mission.transition_to(mission.status.RUNNING):
            print("Error: Failed to start mission", file=sys.stderr)
            return 1

        # Create run context
        context = app.runner.create_context(
            mission=mission,
            agent_id="demo.echo",
            limits=ExecutionLimits(
                max_steps=config.runtime.max_steps,
                timeout_seconds=config.runtime.timeout_seconds,
            ),
        )

        # Get the agent
        agent = app.registry.get("demo.echo")

        # Input data (synthetic only)
        input_data = {"text": "Hello from SandiYudha F0! This is a synthetic test message."}

        # Run the agent
        result = agent.execute(context, input_data)

        # Update mission status
        if result.status == AgentStatus.SUCCEEDED:
            mission.transition_to(mission.status.SUCCEEDED)
        else:
            mission.transition_to(mission.status.FAILED)

        # Evaluate result
        evaluation = app.evaluator.evaluate(result)

        # Format and print mission status
        print(app.status_projector.format_mission_status(mission))
        print()
        print(app.status_projector.format_run_result(result))
        print()

        # Print evaluation summary
        print(f"Safety:  {'[OK] PASSED' if evaluation.safety_passed else '[FAIL] FAILED'}")
        print(f"Quality: {evaluation.quality_score:.2f}")

        if evaluation.safety_failures:
            print("Safety Failures:")
            for failure in evaluation.safety_failures:
                print(f"  - {failure}")

        return 0 if result.status == AgentStatus.SUCCEEDED else 1

    except ConfigError as e:
        print(f"Configuration Error: {e.message}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Error: {type(e).__name__}: {e}", file=sys.stderr)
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
