"""
WSGI config for ozon_api project.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ozon_api.settings')

application = get_wsgi_application() 