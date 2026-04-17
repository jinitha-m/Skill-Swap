"""
ASGI config for SkillSwap project.
"""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SkillSwap.settings')

application = get_asgi_application()
