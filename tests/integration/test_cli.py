"""
Integration tests for CLI commands.

Tests the command-line interface.
"""

import subprocess
import sys


class TestCLIVersion:
    """Tests for --version command."""

    def test_version_flag(self):
        """--version prints version and exits 0."""
        result = subprocess.run(
            [sys.executable, "-m", "sandiyudha", "--version"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0
        assert "0.1.0" in result.stdout

    def test_module_version(self):
        """python -m sandiyudha --version works."""
        result = subprocess.run(
            [sys.executable, "-m", "sandiyudha", "--version"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0
        assert "SandiYudha" in result.stdout


class TestCLIDoctor:
    """Tests for doctor command."""

    def test_doctor_reports_status(self):
        """doctor command reports system status."""
        result = subprocess.run(
            [sys.executable, "-m", "sandiyudha", "doctor"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0
        assert "mock" in result.stdout.lower()
        assert "0.1.0" in result.stdout

    def test_doctor_shows_deferred(self):
        """doctor shows deferred integrations."""
        result = subprocess.run(
            [sys.executable, "-m", "sandiyudha", "doctor"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0
        assert "Deferred" in result.stdout


class TestCLIAgents:
    """Tests for agents command."""

    def test_agents_list(self):
        """agents list shows registered agents."""
        result = subprocess.run(
            [sys.executable, "-m", "sandiyudha", "agents", "list"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0
        assert "demo.echo" in result.stdout
        assert "BUILTIN" in result.stdout


class TestCLIMission:
    """Tests for mission command."""

    def test_mission_demo_succeeds(self):
        """mission demo runs successfully."""
        result = subprocess.run(
            [sys.executable, "-m", "sandiyudha", "mission", "demo"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert result.returncode == 0
        assert "SUCCEEDED" in result.stdout
        assert "mock" in result.stdout.lower()

    def test_mission_demo_shows_safety(self):
        """mission demo shows safety check result."""
        result = subprocess.run(
            [sys.executable, "-m", "sandiyudha", "mission", "demo"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert result.returncode == 0
        assert "Safety" in result.stdout
        assert "PASSED" in result.stdout


class TestCLIHelp:
    """Tests for help output."""

    def test_help_shows_commands(self):
        """Help shows available commands."""
        result = subprocess.run(
            [sys.executable, "-m", "sandiyudha", "--help"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0
        assert "doctor" in result.stdout
        assert "agents" in result.stdout
        assert "mission" in result.stdout
