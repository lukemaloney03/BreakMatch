import requests


MARINE_URL = 'https://marine-api.open-meteo.com/v1/marine'
WEATHER_URL = 'https://api.open-meteo.com/v1/forecast'


def get_marine_forecast(spot):
    response = requests.get(
        MARINE_URL,
        params={
            'latitude': spot.latitude,
            'longitude': spot.longitude,
            'hourly': (
                'wave_height,swell_wave_height,swell_wave_direction,'
                'swell_wave_period,sea_level_height_msl,'
                'sea_surface_temperature'
            ),
            'length_unit': 'imperial',
            'timezone': 'America/Los_Angeles',
            'forecast_days': 7,
        },
        timeout=10,
    )
    response.raise_for_status()
    return response.json()['hourly']


def get_wind_forecast(spot):
    response = requests.get(
        WEATHER_URL,
        params={
            'latitude': spot.latitude,
            'longitude': spot.longitude,
            'hourly': 'wind_speed_10m,wind_direction_10m',
            'wind_speed_unit': 'mph',
            'timezone': 'America/Los_Angeles',
            'forecast_days': 7,
        },
        timeout=10,
    )
    response.raise_for_status()
    return response.json()['hourly']
