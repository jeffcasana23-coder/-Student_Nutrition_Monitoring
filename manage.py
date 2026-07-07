#!/usr/bin/env python
import os
import sys

PROJECT_DIR = os.path.join(os.path.dirname(__file__), "NutriMate_updated (1)", "StudentMonitoring")

if os.path.isdir(PROJECT_DIR):
    os.chdir(PROJECT_DIR)
    sys.path.insert(0, PROJECT_DIR)

if __name__ == "__main__":
    try:
        from manage import main
    except ModuleNotFoundError as exc:
        raise SystemExit(
            "Unable to locate the Django project manage.py. Expected it at: "
            f"{os.path.join(PROJECT_DIR, 'manage.py')}"
        ) from exc

    main()
