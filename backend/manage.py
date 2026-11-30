#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys

# Backend ka default port (Django ka apna default 8000 hai, ye project 8001 use karta hai).
# `python manage.py runserver` bina port ke chalao toh yahi port lagega.
DEFAULT_PORT = "8001"


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
        from django.core.management.commands.runserver import Command as RunserverCommand
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    RunserverCommand.default_port = DEFAULT_PORT
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
