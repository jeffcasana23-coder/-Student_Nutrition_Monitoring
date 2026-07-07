from django import forms

from guidance.models import Consultation
from students.models import Student, StudentScheduleItem


class StudentProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()

    class Meta:
        model = Student
        fields = [
            'student_id', 'date_of_birth', 'gender', 'grade', 'section',
            'height_cm', 'weight_kg', 'blood_type',
            'health_conditions', 'allergies', 'dietary_preferences', 'activity_level',
            'guardian_name', 'guardian_phone', 'emergency_contact', 'emergency_phone',
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'health_conditions': forms.Textarea(attrs={'rows': 3}),
            'allergies': forms.Textarea(attrs={'rows': 2}),
            'dietary_preferences': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.instance.user
        self.fields['first_name'].initial = user.first_name
        self.fields['last_name'].initial = user.last_name
        self.fields['email'].initial = user.email
        for name, field in self.fields.items():
            if name in ('gender', 'activity_level'):
                field.widget.attrs['class'] = 'form-select'
            elif name not in ('health_conditions', 'allergies', 'dietary_preferences'):
                if 'class' not in field.widget.attrs:
                    field.widget.attrs['class'] = 'form-control'

    def save(self, commit=True):
        student = super().save(commit=False)
        user = student.user
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            student.save()
        return student


class StudentScheduleForm(forms.ModelForm):
    class Meta:
        model = StudentScheduleItem
        fields = ['title', 'activity_type', 'scheduled_at', 'reminder_minutes_before', 'notes']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Morning workout'}),
            'activity_type': forms.Select(attrs={'class': 'form-select'}),
            'scheduled_at': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'reminder_minutes_before': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 1440}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Optional notes'}),
        }


class ConsultationResponseForm(forms.Form):
    response = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Confirm attendance, ask a question, or share an update...',
        }),
        label='Your response',
    )
