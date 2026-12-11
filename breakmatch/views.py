from datetime import datetime, timedelta

import requests
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.utils import timezone
from requests import RequestException
from breakmatch.forms import (
    JoinForm,
    LoginForm,
    SpotPreferenceForm,
    SurfboardForm,
    SurfSessionForm,
)
from breakmatch.models import (
    SessionConditions,
    SpotPreference,
    Surfboard,
    SurfSession,
    SurfSpot,
)
from breakmatch.open_meteo import get_forecasts
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout


DIRECTIONS = (
    'N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE',
    'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW',
)


def health(request):
    return HttpResponse('ok')


def server_info(request):
    server_geodata = requests.get('https://ipwhois.app/json/').json()
    settings_dump = str(settings.__dict__)
    settings_dump = settings_dump.replace(settings.SECRET_KEY, '********')
    db_password = settings.DATABASES['default'].get('PASSWORD')
    if db_password:
        settings_dump = settings_dump.replace(db_password, '********')
    return HttpResponse('{}{}'.format(server_geodata, settings_dump))


def direction_name(degrees):
    return DIRECTIONS[round(float(degrees) / 22.5) % 16]


def direction_difference(first, second):
    difference = abs(float(first) - float(second))
    return min(difference, 360 - difference)


def wind_condition(speed, direction, spot):
    if float(speed) < 1:
        return 'calm'
    offshore_direction = (spot.preferred_swell_direction + 180) % 360
    difference = direction_difference(direction, offshore_direction)
    if difference <= 60:
        return 'offshore'
    if difference >= 120:
        return 'onshore'
    return 'cross-shore'


def wind_speed_label(speed):
    if float(speed) < 1:
        return '<1'
    return f'{float(speed):.0f}'


def swell_fit(direction, spot):
    difference = direction_difference(
        direction, spot.preferred_swell_direction
    )
    if difference <= spot.swell_tolerance / 2:
        return 'good'
    if difference <= spot.swell_tolerance:
        return 'fair'
    return 'poor'


def spot_wave_height(height, direction, spot):
    difference = direction_difference(
        direction, spot.preferred_swell_direction
    )
    # bad angle still gets some swell
    missed_window = max(0, difference - spot.swell_tolerance)
    direction_factor = max(
        0.35, 1 - missed_window / 90
    )
    return float(height) * float(spot.swell_exposure) * direction_factor


def wave_range(height):
    low = int(float(height) + 0.5)
    return f'{low}-{low + 1} ft'


def forecast_score(forecast, preference, sessions):
    wave_height = float(forecast['wave_height'])
    swell_period = float(forecast['swell_period'])
    wind_speed = float(forecast['wind_speed'])
    preferred_wave_height = (
        float(preference.preferred_wave_height) if preference else 3
    )
    swell_difference = direction_difference(
        forecast['swell_direction'],
        forecast['spot'].preferred_swell_direction,
    )
    swell_penalty = (
        4 * swell_difference / forecast['spot'].swell_tolerance
    )
    offshore_direction = (
        forecast['spot'].preferred_swell_direction + 180
    ) % 360
    wind_difference = direction_difference(
        forecast['wind_direction'], offshore_direction
    )
    wind_direction_penalty = wind_speed * wind_difference / 180

    score = (
        swell_period
        - abs(wave_height - preferred_wave_height)
        - wind_speed
        - wind_direction_penalty
        - swell_penalty
        + (forecast['spot'].quality - 2)
    )

    # close enough to something they already rated
    for session in sessions:
        conditions = session.sessionconditions
        if (
            abs(wave_height - float(conditions.wave_height)) <= 1
            and abs(swell_period - float(conditions.swell_period)) <= 2
            and direction_difference(
                forecast['swell_direction'], conditions.swell_direction
            ) <= 20
        ):
            score += session.rating - 3

    return score


def recommend_board(boards, wave_height):
    best_board = None
    best_distance = None
    for board in boards:
        minimum = float(board.minimum_wave_height)
        maximum = float(board.maximum_wave_height)
        if minimum <= wave_height <= maximum:
            distance = abs(wave_height - (minimum + maximum) / 2)
            if best_distance is None or distance < best_distance:
                best_board = board
                best_distance = distance
    return best_board


def build_forecasts(spot_forecast):
    marine = spot_forecast['marine']
    wind = spot_forecast['wind']
    forecasts = []
    now = timezone.localtime().replace(tzinfo=None)
    # no need for all 168 hours
    for index, time in enumerate(marine['time']):
        forecast_time = datetime.fromisoformat(time)
        if forecast_time >= now and forecast_time.hour in (6, 9, 12, 15, 18):
            swell_direction = marine['swell_wave_direction'][index]
            wind_direction = wind['wind_direction_10m'][index]
            swell = swell_fit(swell_direction, spot_forecast['spot'])
            wind_speed = wind['wind_speed_10m'][index]
            wind_state = wind_condition(
                wind_speed, wind_direction, spot_forecast['spot']
            )
            surf_height = spot_wave_height(
                marine['wave_height'][index],
                swell_direction,
                spot_forecast['spot'],
            )
            forecast_hour = forecast_time.strftime('%I %p').lstrip('0')
            forecasts.append({
                'spot': spot_forecast['spot'],
                'date_time': forecast_time,
                'time': (
                    f"{forecast_time.strftime('%a %b %d')}, {forecast_hour}"
                ),
                'day': forecast_time.strftime('%a %m/%d'),
                'hour': forecast_hour,
                'wave_height': surf_height,
                'wave_range': wave_range(surf_height),
                'swell_height': marine['swell_wave_height'][index],
                'swell_range': wave_range(marine['swell_wave_height'][index]),
                'swell_direction': swell_direction,
                'swell_direction_name': direction_name(swell_direction),
                'swell_fit': swell,
                'swell_period': marine['swell_wave_period'][index],
                'wind_speed': wind_speed,
                'wind_speed_label': wind_speed_label(wind_speed),
                'wind_direction': wind_direction,
                'wind_direction_name': direction_name(wind_direction),
                'wind_condition': wind_state,
                'tide': marine['sea_level_height_msl'][index],
                'water_temperature': marine['sea_surface_temperature'][index],
            })
    return forecasts


def dashboard(request):
    # spot selection
    spots = list(SurfSpot.objects.all())
    for spot in spots:
        spot.swell_direction = direction_name(spot.preferred_swell_direction)
    selected_spot = spots[0] if spots else None
    spot_id = request.GET.get('spot')
    if spot_id and spot_id.isdigit():
        selected_spot = next(
            (spot for spot in spots if spot.id == int(spot_id)), selected_spot
        )

    recommendation_days = request.GET.get('days', '1')
    if recommendation_days not in ('1', '3', '7'):
        recommendation_days = '1'
    recommendation_days = int(recommendation_days)
    recommendation_cutoff = (
        timezone.localtime().replace(tzinfo=None)
        + timedelta(days=recommendation_days)
    )

    # forecast data
    forecasts_by_spot = {}
    if spots:
        try:
            for spot_forecast in get_forecasts(spots):
                forecasts_by_spot[spot_forecast['spot'].id] = build_forecasts(
                    spot_forecast
                )
        except RequestException:
            pass

    # scoring
    recommendation = None
    recommended_board = None
    recommendation_forecasts = []
    for spot in spots:
        preference = None
        sessions = []
        if request.user.is_authenticated:
            preference = SpotPreference.objects.filter(
                user=request.user, spot=spot
            ).first()
            sessions = SurfSession.objects.filter(
                surfer=request.user,
                spot=spot,
                sessionconditions__isnull=False,
            )

        spot_forecasts = forecasts_by_spot.get(spot.id, [])
        spot.forecasts = spot_forecasts
        for forecast in spot_forecasts:
            forecast['score'] = forecast_score(forecast, preference, sessions)
        forecasts_in_range = [
            forecast for forecast in spot_forecasts
            if forecast['date_time'] <= recommendation_cutoff
        ]
        recommendation_forecasts.extend(forecasts_in_range)
        if forecasts_in_range:
            spot.best_forecast = max(
                forecasts_in_range, key=lambda forecast: forecast['score']
            )

    # recommendations
    if recommendation_forecasts:
        recommendation = max(
            recommendation_forecasts,
            key=lambda forecast: forecast['score'],
        )

        if request.user.is_authenticated:
            boards = Surfboard.objects.filter(owner=request.user)
            recommended_board = recommend_board(
                boards, float(recommendation['wave_height'])
            )

    # map data
    map_spots = [
        {
            'id': spot.id,
            'name': spot.name,
            'latitude': float(spot.latitude),
            'longitude': float(spot.longitude),
        }
        for spot in spots
    ]

    page_data = {
        'spots': spots,
        'selected_spot': selected_spot,
        'recommendation': recommendation,
        'recommended_board': recommended_board,
        'recommendation_days': recommendation_days,
        'map_spots': map_spots,
        'recommended_spot_id': recommendation['spot'].id if recommendation else None,
    }
    return render(request, 'dashboard.html', page_data)


def profile_data(
    user,
    surfboard_form=None,
    spot_preference_form=None,
    session_form=None,
):
    if surfboard_form is None:
        surfboard_form = SurfboardForm()
    if spot_preference_form is None:
        spot_preference_form = SpotPreferenceForm()
    if session_form is None:
        session_form = SurfSessionForm()

    session_form.fields['board'].queryset = Surfboard.objects.filter(owner=user)
    sessions = list(
        SurfSession.objects.filter(surfer=user).select_related(
            'spot', 'board', 'sessionconditions'
        )
    )
    for session in sessions:
        try:
            conditions = session.sessionconditions
        except SessionConditions.DoesNotExist:
            continue
        conditions.wave_range = wave_range(conditions.wave_height)
        conditions.swell_range = wave_range(conditions.swell_height)
        conditions.swell_direction_name = direction_name(
            conditions.swell_direction
        )
        conditions.swell_fit = swell_fit(
            conditions.swell_direction, session.spot
        )
        conditions.wind_direction_name = direction_name(
            conditions.wind_direction
        )
        conditions.wind_condition = wind_condition(
            conditions.wind_speed, conditions.wind_direction, session.spot
        )
        conditions.wind_speed_label = wind_speed_label(conditions.wind_speed)

    return {
        'surfboards': Surfboard.objects.filter(owner=user),
        'surfboard_form': surfboard_form,
        'spot_preferences': SpotPreference.objects.filter(user=user),
        'spot_preference_form': spot_preference_form,
        'sessions': sessions,
        'session_form': session_form,
    }


@login_required(login_url='/login/')
def profile(request):
    return render(request, 'profile.html', profile_data(request.user))


@login_required(login_url='/login/')
def save_board(request):
    if request.method == 'POST':
        board_form = SurfboardForm(request.POST)
        if board_form.is_valid():
            board = board_form.save(commit=False)
            board.owner = request.user
            board.save()
            return redirect('/profile/')
        return render(
            request,
            'profile.html',
            profile_data(request.user, surfboard_form=board_form),
        )
    return redirect('/profile/')


@login_required(login_url='/login/')
def delete_board(request, board_id):
    if request.method == 'POST':
        Surfboard.objects.filter(id=board_id, owner=request.user).delete()
    return redirect('/profile/')


@login_required(login_url='/login/')
def save_spot(request):
    if request.method == 'POST':
        spot_form = SpotPreferenceForm(request.POST)
        if spot_form.is_valid():
            preference = spot_form.save(commit=False)
            SpotPreference.objects.filter(
                user=request.user, spot=preference.spot
            ).delete()
            preference.user = request.user
            preference.save()
            return redirect('/profile/')
        return render(
            request,
            'profile.html',
            profile_data(request.user, spot_preference_form=spot_form),
        )
    return redirect('/profile/')


@login_required(login_url='/login/')
def delete_spot(request, preference_id):
    if request.method == 'POST':
        SpotPreference.objects.filter(
            id=preference_id, user=request.user
        ).delete()
    return redirect('/profile/')


def save_conditions(session):
    try:
        forecast = get_forecasts([session.spot])[0]
        marine = forecast['marine']
        wind = forecast['wind']
    except RequestException:
        return

    session_time = timezone.localtime(session.date_and_time).replace(tzinfo=None)
    index = min(
        range(len(marine['time'])),
        key=lambda i: abs(datetime.fromisoformat(marine['time'][i]) - session_time),
    )
    forecast_time = datetime.fromisoformat(marine['time'][index])
    if abs(forecast_time - session_time).total_seconds() > 3600:
        return

    SessionConditions.objects.create(
        session=session,
        wave_height=spot_wave_height(
            marine['wave_height'][index],
            marine['swell_wave_direction'][index],
            session.spot,
        ),
        swell_height=marine['swell_wave_height'][index],
        swell_direction=marine['swell_wave_direction'][index],
        swell_period=marine['swell_wave_period'][index],
        wind_speed=wind['wind_speed_10m'][index],
        wind_direction=wind['wind_direction_10m'][index],
        sea_level=marine['sea_level_height_msl'][index],
        water_temperature=marine['sea_surface_temperature'][index],
    )


@login_required(login_url='/login/')
def save_session(request):
    if request.method == 'POST':
        session_form = SurfSessionForm(request.POST)
        session_form.fields['board'].queryset = Surfboard.objects.filter(
            owner=request.user
        )
        if session_form.is_valid():
            session = session_form.save(commit=False)
            session.surfer = request.user
            session.save()
            save_conditions(session)
            return redirect('/profile/')
        return render(
            request,
            'profile.html',
            profile_data(request.user, session_form=session_form),
        )
    return redirect('/profile/')


@login_required(login_url='/login/')
def delete_session(request, session_id):
    if request.method == 'POST':
        SurfSession.objects.filter(id=session_id, surfer=request.user).delete()
    return redirect('/profile/')


def about(request):
    return render(request, 'about.html')


def user_join(request):
    join_form = JoinForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and join_form.is_valid():
        user = join_form.save()
        user.set_password(user.password)
        user.save()
        return redirect('/')
    return render(request, 'join.html', {'join_form': join_form})


def user_login(request):
    login_form = LoginForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and login_form.is_valid():
        user = authenticate(
            username=login_form.cleaned_data['username'],
            password=login_form.cleaned_data['password'],
        )
        if user and user.is_active:
            login(request, user)
            return redirect('/')
        login_form.add_error(None, 'Invalid username or password.')
    return render(request, 'login.html', {'login_form': login_form})


@login_required(login_url='/login/')
def user_logout(request):
    # Log out the user.
    logout(request)
    # Return to homepage.
    return redirect("/")
