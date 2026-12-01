from django import forms
from django.contrib.auth.models import User
from django.utils import timezone

from breakmatch.models import SpotPreference, Surfboard, SurfSession


BOARD_TYPES = ('Shortboard', 'Longboard', 'Fish', 'Mid-length', 'Other')
RATINGS = (
    (1, '1 - Poor'),
    (2, '2 - Fair'),
    (3, '3 - Good'),
    (4, '4 - Very good'),
    (5, '5 - Excellent'),
)


def number_field(minimum, maximum, step='0.5'):
    return forms.DecimalField(
        min_value=minimum,
        max_value=maximum,
        decimal_places=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': step}),
    )


def slider_field(minimum, maximum, initial, step='0.5'):
    field = number_field(minimum, maximum, step)
    field.initial = initial
    field.widget.input_type = 'range'
    field.widget.attrs['class'] = 'custom-range'
    return field


class JoinForm(forms.ModelForm):
    password = forms.CharField(
        min_length=8,
        help_text='At least 8 characters',
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )
    email = forms.EmailField()

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email', 'password')
        help_texts = {'username': None}


class LoginForm(forms.Form):
    username = forms.CharField()
    password = forms.CharField(widget=forms.PasswordInput())


class SurfboardForm(forms.ModelForm):
    board_type = forms.ChoiceField(
        choices=[(board_type, board_type) for board_type in BOARD_TYPES]
    )
    length_feet = forms.IntegerField(
        min_value=4,
        max_value=12,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 6}),
    )
    length_inches = forms.IntegerField(
        min_value=0,
        max_value=11,
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 2}),
    )
    volume = number_field(10, 150)
    minimum_wave_height = number_field(0, 20)
    maximum_wave_height = number_field(0, 20)

    class Meta:
        model = Surfboard
        fields = (
            'name',
            'board_type',
            'volume',
            'minimum_wave_height',
            'maximum_wave_height',
        )
        widgets = {'name': forms.TextInput(attrs={'placeholder': 'Daily Driver'})}

    def clean(self):
        cleaned_data = super().clean()
        minimum = cleaned_data.get('minimum_wave_height')
        maximum = cleaned_data.get('maximum_wave_height')
        if minimum is not None and maximum is not None and minimum > maximum:
            self.add_error(
                'maximum_wave_height',
                'Maximum wave height must be at least the minimum.',
            )
        return cleaned_data

    def save(self, commit=True):
        board = super().save(commit=False)
        feet = self.cleaned_data['length_feet']
        inches = self.cleaned_data.get('length_inches')
        board.length = f'{feet} ft'
        if inches:
            board.length += f' {inches}'
        if commit:
            board.save()
        return board


class SpotPreferenceForm(forms.ModelForm):
    preferred_wave_height = slider_field(0, 20, 3)
    preferred_period = slider_field(1, 25, 12)
    preferred_wind_speed = slider_field(0, 40, 5, '1')
    preferred_tide = slider_field(-3, 10, 1)

    class Meta:
        model = SpotPreference
        fields = (
            'spot',
            'preferred_wave_height',
            'preferred_period',
            'preferred_wind_speed',
            'preferred_tide',
        )
        widgets = {'spot': forms.Select(attrs={'id': 'id_preference_spot'})}


class SurfSessionForm(forms.ModelForm):
    duration = forms.IntegerField(
        min_value=15,
        max_value=720,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '15'}),
    )
    rating = forms.TypedChoiceField(
        choices=RATINGS,
        coerce=int,
        widget=forms.RadioSelect(),
    )
    notes = forms.CharField(
        required=False,
        max_length=500,
        help_text='500 characters max',
        widget=forms.Textarea(
            attrs={'rows': 3, 'placeholder': 'Anything worth remembering'}
        ),
    )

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
        widgets = {
            'spot': forms.Select(attrs={'id': 'id_session_spot'}),
            'date_and_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        now = timezone.localtime().strftime('%Y-%m-%dT%H:%M')
        self.fields['date_and_time'].widget.attrs['max'] = now

    def clean_date_and_time(self):
        date_and_time = self.cleaned_data['date_and_time']
        if date_and_time > timezone.now():
            raise forms.ValidationError('Session date cannot be in the future.')
        return date_and_time
