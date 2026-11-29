from django import forms
from django.contrib.auth.models import User
from breakmatch.models import SpotPreference, Surfboard, SurfSession
    
class JoinForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}))
    email = forms.CharField(widget=forms.TextInput(attrs={'size': '30'}))
    class Meta():
        model = User
        fields = ('first_name', 'last_name', 'username', 'email', 'password')
        help_texts = {
            'username': None
        }

class LoginForm(forms.Form):
    username = forms.CharField()
    password = forms.CharField(widget=forms.PasswordInput())


class SurfboardForm(forms.ModelForm):
    class Meta:
        model = Surfboard
        fields = (
            'name',
            'board_type',
            'length',
            'volume',
            'minimum_wave_height',
            'maximum_wave_height',
        )


class SpotPreferenceForm(forms.ModelForm):
    class Meta:
        model = SpotPreference
        fields = (
            'spot',
            'preferred_wave_height',
            'preferred_period',
            'preferred_wind_speed',
            'preferred_tide',
        )


class SurfSessionForm(forms.ModelForm):
    rating = forms.IntegerField(min_value=1, max_value=5)

    class Meta:
        model = SurfSession
        fields = (
            'spot',
            'board',
            'date_and_time',
            'duration',
            'rating',
            'notes',
        )
        labels = {'duration': 'Duration (minutes)'}
        widgets = {
            'date_and_time': forms.DateTimeInput(attrs={'type': 'datetime-local'})
        }
