from django.shortcuts import render, redirect
from breakmatch.forms import JoinForm, LoginForm, SpotPreferenceForm, SurfboardForm
from breakmatch.models import SpotPreference, Surfboard
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponse

@login_required(login_url='/login/')
def dashboard(request):
    return render(request, 'dashboard.html')

@login_required(login_url='/login/')
def profile(request):
    page_data = {
        'surfboards': Surfboard.objects.filter(owner=request.user),
        'surfboard_form': SurfboardForm(),
        'spot_preferences': SpotPreference.objects.filter(user=request.user),
        'spot_preference_form': SpotPreferenceForm(),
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
