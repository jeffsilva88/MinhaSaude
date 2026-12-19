from django.conf import settings


def features(request):
    return {
        "activity_simulation": settings.ACTIVITY_SIMULATION,
        "hydration_simulation": settings.HYDRATION_SIMULATION,
        "nutrition_simulation": settings.NUTRITION_SIMULATION,
        "glucose_simulation": settings.GLUCOSE_SIMULATION,
        "pressure_simulation": settings.PRESSURE_SIMULATION,
    }
