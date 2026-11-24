from django.contrib import admin

from breakmatch.models import (
    SessionConditions,
    SpotPreference,
    Surfboard,
    SurfSession,
    SurfSpot,
)


admin.site.register(
    [SurfSpot, Surfboard, SpotPreference, SurfSession, SessionConditions]
)
