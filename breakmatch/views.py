from datetime import datetime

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
from django.http import HttpResponse


def forecast_score(forecast, preference, sessions):
    wave_height = float(forecast['wave_height'])
    swell_period = float(forecast['swell_period'])
    wind_speed = float(forecast['wind_speed'])

    if preference:
        score = -(
            abs(wave_height - float(preference.preferred_wave_height))
            + abs(swell_period - float(preference.preferred_period))
            + abs(wind_speed - float(preference.preferred_wind_speed))
            + abs(float(forecast['tide']) - float(preference.preferred_tide))
        )
    else:
        score = swell_period - wind_speed

    # close enough to something they already rated
    for session in sessions:
        conditions = session.sessionconditions
        if (
            abs(wave_height - float(conditions.wave_height)) <= 1
            and abs(swell_period - float(conditions.swell_period)) <= 2
        ):
            score += session.rating - 3

    return score


def recommend_board(boards, wave_height):
    for board in boards:
        if (
            float(board.minimum_wave_height) <= wave_height
            <= float(board.maximum_wave_height)
        ):
            return board
    return None


def build_forecasts(spot_forecast):
    marine = spot_forecast['marine']
    wind = spot_forecast['wind']
    forecasts = []
    now = timezone.localtime().replace(tzinfo=None)
    # no need for all 168 hours
    for index, time in enumerate(marine['time']):
        forecast_time = datetime.fromisoformat(time)
        if forecast_time >= now and forecast_time.hour in (6, 9, 12, 15, 18):
            forecasts.append({
                'spot': spot_forecast['spot'],
                'time': forecast_time.strftime('%a %b %d, %I %p'),
                'wave_height': marine['wave_height'][index],
                'swell_height': marine['swell_wave_height'][index],
                'swell_direction': marine['swell_wave_direction'][index],
                'swell_period': marine['swell_wave_period'][index],
                'wind_speed': wind['wind_speed_10m'][index],
                'wind_direction': wind['wind_direction_10m'][index],
                'tide': marine['sea_level_height_msl'][index],
                'water_temperature': marine['sea_surface_temperature'][index],
            })
        if len(forecasts) == 10:
            break
    return forecasts


def dashboard(request):
    # spot selection
    spots = list(SurfSpot.objects.all())
    selected_spot = spots[0] if spots else None
    spot_id = request.GET.get('spot')
    if spot_id and spot_id.isdigit():
        selected_spot = next(
            (spot for spot in spots if spot.id == int(spot_id)), selected_spot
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
    spot_recommendation = None
    recommended_board = None
    all_forecasts = []
    has_preferences = (
        request.user.is_authenticated
        and SpotPreference.objects.filter(user=request.user).exists()
    )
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

        for forecast in forecasts_by_spot.get(spot.id, []):
            forecast['score'] = forecast_score(forecast, preference, sessions)
            if not has_preferences or preference:
                all_forecasts.append(forecast)

    # recommendations
    forecasts = forecasts_by_spot.get(selected_spot.id, []) if selected_spot else []
    if forecasts:
        spot_recommendation = max(
            forecasts, key=lambda forecast: forecast['score']
        )

    if all_forecasts:
        recommendation = max(
            all_forecasts, key=lambda forecast: forecast['score']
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
        'forecasts': forecasts,
        'recommendation': recommendation,
        'spot_recommendation': spot_recommendation,
        'recommended_board': recommended_board,
        'map_spots': map_spots,
        'recommended_spot_id': recommendation['spot'].id if recommendation else None,
    }
    return render(request, 'dashboard.html', page_data)

@login_required(login_url='/login/')
def profile(request):
    session_form = SurfSessionForm()
    session_form.fields['board'].queryset = Surfboard.objects.filter(
        owner=request.user
    )
    page_data = {
        'surfboards': Surfboard.objects.filter(owner=request.user),
        'surfboard_form': SurfboardForm(),
        'spot_preferences': SpotPreference.objects.filter(user=request.user),
        'spot_preference_form': SpotPreferenceForm(),
        'sessions': SurfSession.objects.filter(surfer=request.user),
        'session_form': session_form,
    }
    return render(request, 'profile.html', page_data)


@login_required(login_url='/login/')
def save_board(request):
    if request.method == 'POST':
        board_form = SurfboardForm(request.POST)
        if board_form.is_valid():
            board = board_form.save(commit=False)
            board.owner = request.user
            board.save()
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
        wave_height=marine['wave_height'][index],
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


@login_required(login_url='/login/')
def delete_session(request, session_id):
    if request.method == 'POST':
        SurfSession.objects.filter(id=session_id, surfer=request.user).delete()
    return redirect('/profile/')

def about(request):
    return render(request, 'about.html')

def user_join(request):
    if (request.method == "POST"):
        join_form = JoinForm(request.POST)
        if (join_form.is_valid()):
            # Save form data to DB
            user = join_form.save()
            # Encrypt the password
            user.set_password(user.password)
            # Save encrypted password to DB
            user.save()
            # Success! Redirect to home page.
            return redirect("/")
        else:
            # Form invalid, print errors to console
            page_data = { "join_form": join_form }
            return render(request, 'join.html', page_data)
    else:
        page_data = { "join_form": JoinForm }
        return render(request, 'join.html', page_data)

def user_login(request):
    if (request.method == 'POST'):
        login_form = LoginForm(request.POST)
        if login_form.is_valid():
            # First get the username and password supplied
            username = login_form.cleaned_data["username"]
            password = login_form.cleaned_data["password"]
            # Django's built-in authentication function:
            user = authenticate(username=username, password=password)
            # If we have a user
            if user:
                #Check it the account is active
                if user.is_active:
                    # Log the user in.
                    login(request,user)
                    # Send the user back to homepage
                    return redirect("/")
                else:
                    # If account is not active:
                    return HttpResponse("Your account is not active.")
            else:
                print("Someone tried to login and failed.")
                print("They used username: {} and password: {}".format(username,password))
                return render(request, 'login.html', {"login_form": LoginForm})
    else:
        #Nothing has been provided for username or password.
        return render(request, 'login.html', {"login_form": LoginForm})

@login_required(login_url='/login/')    
def user_logout(request):
    # Log out the user.
    logout(request)
    # Return to homepage.
    return redirect("/")
