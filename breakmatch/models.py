from django.contrib.auth.models import User
from django.db import models


class SurfSpot(models.Model):
    name = models.CharField(max_length=100)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    break_type = models.CharField(max_length=30)
    preferred_swell_direction = models.PositiveSmallIntegerField()
    swell_tolerance = models.PositiveSmallIntegerField(default=45)
    quality = models.PositiveSmallIntegerField(default=2)
    swell_exposure = models.DecimalField(
        max_digits=3, decimal_places=2, default=1
    )

    def __str__(self):
        return self.name


class Surfboard(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    board_type = models.CharField(max_length=30)
    length = models.CharField(max_length=10)
    volume = models.DecimalField(max_digits=5, decimal_places=1)
    minimum_wave_height = models.DecimalField(max_digits=4, decimal_places=1)
    maximum_wave_height = models.DecimalField(max_digits=4, decimal_places=1)

    def __str__(self):
        return self.name


class SpotPreference(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    spot = models.ForeignKey(SurfSpot, on_delete=models.CASCADE)
    preferred_wave_height = models.DecimalField(max_digits=4, decimal_places=1)

    class Meta:
        unique_together = ("user", "spot")


class SurfSession(models.Model):
    surfer = models.ForeignKey(User, on_delete=models.CASCADE)
    spot = models.ForeignKey(SurfSpot, on_delete=models.CASCADE)
    board = models.ForeignKey(
        Surfboard, on_delete=models.SET_NULL, null=True, blank=True
    )
    date_and_time = models.DateTimeField()
    duration = models.PositiveIntegerField()
    rating = models.PositiveSmallIntegerField()
    notes = models.TextField(blank=True)

    @property
    def duration_display(self):
        hours, minutes = divmod(self.duration, 60)
        if hours and minutes:
            return f'{hours} hr {minutes} min'
        if hours:
            return f'{hours} hr'
        return f'{minutes} min'


class SessionConditions(models.Model):
    session = models.OneToOneField(SurfSession, on_delete=models.CASCADE)
    wave_height = models.DecimalField(max_digits=4, decimal_places=1)
    swell_height = models.DecimalField(max_digits=4, decimal_places=1)
    swell_direction = models.PositiveSmallIntegerField()
    swell_period = models.DecimalField(max_digits=4, decimal_places=1)
    wind_speed = models.DecimalField(max_digits=4, decimal_places=1)
    wind_direction = models.PositiveSmallIntegerField()
    sea_level = models.DecimalField(max_digits=5, decimal_places=2)
    water_temperature = models.DecimalField(max_digits=4, decimal_places=1)
