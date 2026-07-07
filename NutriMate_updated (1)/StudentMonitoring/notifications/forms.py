from django import forms

from notifications.models import ReminderPreference


class ReminderPreferenceForm(forms.ModelForm):
    class Meta:
        model = ReminderPreference
        fields = [
            'meal_reminder_enabled', 'meal_reminder_time',
            'water_reminder_enabled', 'water_reminder_time',
            'exercise_reminder_enabled', 'exercise_reminder_time',
            'email_notifications',
        ]
        widgets = {
            'meal_reminder_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'water_reminder_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'exercise_reminder_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ('meal_reminder_enabled', 'water_reminder_enabled',
                     'exercise_reminder_enabled', 'email_notifications'):
            self.fields[name].widget.attrs['class'] = 'form-check-input'
