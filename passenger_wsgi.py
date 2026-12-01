"""Passenger WSGI entry point for cPanel."""

import os
import sys
from pathlib import Path

project_root = str(Path(__file__).resolve().parent)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'marketplace_project.settings')

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
