import requests


MARINE_URL = 'https://marine-api.open-meteo.com/v1/marine'
WEATHER_URL = 'https://api.open-meteo.com/v1/forecast'


def get_forecasts(spots):
    spots = list(spots)
    if not spots:
        return []

    # batch spots or make 14 requests
    coordinates = {
        'latitude': ','.join(str(spot.latitude) for spot in spots),
        'longitude': ','.join(str(spot.longitude) for spot in spots),
    }
    marine_response = requests.get(
        MARINE_URL,
        params={
            **coordinates,
            'hourly': (
                'wave_height,swell_wave_height,swell_wave_direction,'
                'swell_wave_period,sea_level_height_msl,'
                'sea_surface_temperature'
            ),
            'length_unit': 'imperial',
            'temperature_unit': 'fahrenheit',
            'timezone': 'America/Los_Angeles',
            'forecast_days': 7,
        },
        timeout=10,
    )
    wind_response = requests.get(
        WEATHER_URL,
        params={
            **coordinates,
            'hourly': 'wind_speed_10m,wind_direction_10m',
            'wind_speed_unit': 'mph',
            'timezone': 'America/Los_Angeles',
            'forecast_days': 7,
        },
        timeout=10,
    )
    marine_response.raise_for_status()
    wind_response.raise_for_status()

    marine_data = marine_response.json()
    wind_data = wind_response.json()
    # one spot comes back shaped different for some reason
    if len(spots) == 1:
        marine_data = [marine_data]
        wind_data = [wind_data]

    return [
        {
            'spot': spot,
            'marine': marine['hourly'],
            'wind': wind['hourly'],
        }
        for spot, marine, wind in zip(spots, marine_data, wind_data)
    ]
