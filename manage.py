"""Run Django commands for the KanMind project."""

import os
import sys

from django.core.management import execute_from_command_line


def main():
    """Run management commands using the project settings."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
