#!/usr/bin/env python3
"""
Verification script for project setup.

This script verifies that all required files and directories are in place.
"""

import os
import sys
from pathlib import Path


def check_file(path: str, description: str) -> bool:
    """Check if a file exists."""
    if Path(path).is_file():
        print(f"✓ {description}: {path}")
        return True
    else:
        print(f"✗ {description}: {path} (MISSING)")
        return False


def check_directory(path: str, description: str) -> bool:
    """Check if a directory exists."""
    if Path(path).is_dir():
        print(f"✓ {description}: {path}")
        return True
    else:
        print(f"✗ {description}: {path} (MISSING)")
        return False


def main() -> int:
    """Run verification checks."""
    print("=" * 70)
    print("BharatHealth Orchestrator - Project Setup Verification")
    print("=" * 70)
    print()

    checks = []

    # Root files
    print("Root Configuration Files:")
    checks.append(check_file("requirements.txt", "Production dependencies"))
    checks.append(check_file("requirements-dev.txt", "Development dependencies"))
    checks.append(check_file("pyproject.toml", "Project metadata"))
    checks.append(check_file("pytest.ini", "Pytest configuration"))
    checks.append(check_file(".env.example", "Environment template"))
    checks.append(check_file(".gitignore", "Git ignore rules"))
    checks.append(check_file("README.md", "Project README"))
    checks.append(check_file("SETUP.md", "Setup guide"))
    print()

    # Source directories
    print("Source Code Structure:")
    checks.append(check_directory("src", "Source directory"))
    checks.append(check_file("src/__init__.py", "Source package init"))
    checks.append(check_file("src/config.py", "Configuration module"))
    checks.append(check_directory("src/api", "API layer"))
    checks.append(check_file("src/api/__init__.py", "API package init"))
    checks.append(check_file("src/api/main.py", "FastAPI application"))
    checks.append(check_directory("src/services", "Services layer"))
    checks.append(check_file("src/services/__init__.py", "Services package init"))
    checks.append(check_directory("src/models", "Data models"))
    checks.append(check_file("src/models/__init__.py", "Models package init"))
    checks.append(check_directory("src/abdm", "ABDM integration"))
    checks.append(check_file("src/abdm/__init__.py", "ABDM package init"))
    checks.append(check_directory("src/orchestrator", "Orchestrator"))
    checks.append(check_file("src/orchestrator/__init__.py", "Orchestrator package init"))
    checks.append(check_directory("src/security", "Security layer"))
    checks.append(check_file("src/security/__init__.py", "Security package init"))
    checks.append(check_directory("src/utils", "Utilities"))
    checks.append(check_file("src/utils/__init__.py", "Utils package init"))
    print()

    # Test directories
    print("Test Structure:")
    checks.append(check_directory("tests", "Tests directory"))
    checks.append(check_file("tests/__init__.py", "Tests package init"))
    checks.append(check_file("tests/conftest.py", "Pytest configuration"))
    checks.append(check_directory("tests/unit", "Unit tests"))
    checks.append(check_file("tests/unit/__init__.py", "Unit tests package init"))
    checks.append(check_file("tests/unit/test_config.py", "Config unit tests"))
    checks.append(check_directory("tests/integration", "Integration tests"))
    checks.append(check_file("tests/integration/__init__.py", "Integration tests package init"))
    checks.append(check_directory("tests/property", "Property-based tests"))
    checks.append(check_file("tests/property/__init__.py", "Property tests package init"))
    print()

    # Infrastructure
    print("Infrastructure:")
    checks.append(check_directory("infrastructure", "Infrastructure directory"))
    checks.append(check_file("infrastructure/__init__.py", "Infrastructure package init"))
    print()

    # Summary
    print("=" * 70)
    passed = sum(checks)
    total = len(checks)
    print(f"Verification Results: {passed}/{total} checks passed")
    print("=" * 70)

    if passed == total:
        print("\n✓ All checks passed! Project structure is complete.")
        print("\nNext steps:")
        print("1. Create a virtual environment: python -m venv venv")
        print("2. Activate it: venv\\Scripts\\activate (Windows) or source venv/bin/activate (Unix)")
        print("3. Install dependencies: pip install -r requirements.txt -r requirements-dev.txt")
        print("4. Configure .env: cp .env.example .env")
        print("5. Run tests: pytest")
        print("\nSee SETUP.md for detailed instructions.")
        return 0
    else:
        print(f"\n✗ {total - passed} checks failed. Please review the missing items above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
