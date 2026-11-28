from django.shortcuts import render, redirect
from breakmatch.forms import JoinForm, LoginForm, SurfboardForm
from breakmatch.models import Surfboard
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponse

@login_required(login_url='/login/')
def dashboard(request):
    return render(request, 'dashboard.html')

@login_required(login_url='/login/')
def profile(request):
    surfboard_form = SurfboardForm(request.POST or None)
    if request.method == 'POST' and surfboard_form.is_valid():
        surfboard = surfboard_form.save(commit=False)
        surfboard.owner = request.user
        surfboard.save()
        return redirect('/profile/')

    page_data = {
        'surfboards': Surfboard.objects.filter(owner=request.user),
        'surfboard_form': surfboard_form,
    }
    return render(request, 'profile.html', page_data)


@login_required(login_url='/login/')
def delete_surfboard(request, surfboard_id):
    if request.method == 'POST':
        Surfboard.objects.filter(id=surfboard_id, owner=request.user).delete()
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
