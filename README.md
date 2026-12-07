# BreakMatch

BreakMatch helps surfers decide where and when to surf and which board to bring. It compares upcoming conditions across surf spots with each spot's characteristics, a user's preferences, and their previous sessions.

Live site: [breakmatch.surf](https://breakmatch.surf)

## Features

- Seven day surf forecasts for spots in Orange County
- Interactive map of supported surf spots
- Surf spot, time, and board recommendations
- Saved surfboards and preferred spots
- Surf session logging with recorded conditions and ratings

Forecast data comes from the [Open-Meteo Marine Weather API](https://open-meteo.com/en/docs/marine-weather-api).

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata surf_spots
python manage.py runserver
```

Open [http://localhost:8000](http://localhost:8000).

## Deployment

BreakMatch is deployed to Google Cloud with Docker, Nginx, Gunicorn, a two-server managed instance group, an HTTPS load balancer, and Cloud SQL for PostgreSQL.
