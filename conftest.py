# conftest.py
from hypothesis import settings

# Apply to all tests — 2 seconds deadline (2000 ms)
settings.register_profile("default", deadline=2000)
settings.load_profile("default")