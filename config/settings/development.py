from .base import *  # noqa: F403
from .base import MIDDLEWARE, os

DEBUG = os.getenv("DJANGO_DEBUG", "False") == "True"


MIDDLEWARE = [
    MIDDLEWARE[0],
    "whitenoise.middleware.WhiteNoiseMiddleware",
    *MIDDLEWARE[1:],
]
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = True
GLUCOSE_SIMULATION = True
PRESSURE_SIMULATION = True
NUTRITION_SIMULATION = True
HYDRATION_SIMULATION = True
ACTIVITY_SIMULATION = True
