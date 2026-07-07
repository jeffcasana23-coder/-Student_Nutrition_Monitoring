from django import forms
from django.core.exceptions import PermissionDenied

from guidance.models import Consultation, GuidanceNote
from students.models import GuidanceCounselor, Student
from students.services.assignment_service import assign_default_counselor, sync_unassigned_students


def get_counselor_profile(user):
    try:
        return GuidanceCounselor.objects.get(user=user)
    except GuidanceCounselor.DoesNotExist as exc:
        raise PermissionDenied from exc


def get_accessible_students(user):
    if user.role == 'admin':
        return Student.objects.select_related('user', 'assigned_counselor__user').all()
    counselor = get_counselor_profile(user)
    sync_unassigned_students(counselor)
    return Student.objects.filter(assigned_counselor=counselor).select_related('user')


def counselor_can_access_student(user, student):
    if user.role == 'admin':
        return True
    if user.role != 'counselor':
        return False
    counselor = get_counselor_profile(user)
    if not student.assigned_counselor_id:
        assign_default_counselor(student)
    return student.assigned_counselor_id == counselor.id


class ConsultationForm(forms.ModelForm):
    class Meta:
        model = Consultation
        fields = ['student', 'scheduled_at', 'duration_minutes', 'topic', 'notes', 'status']
        widgets = {
            'student': forms.Select(attrs={'class': 'form-select'}),
            'scheduled_at': forms.DateTimeInput(
                attrs={'class': 'form-control', 'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'duration_minutes': forms.NumberInput(attrs={'class': 'form-control'}),
            'topic': forms.TextInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['scheduled_at'].input_formats = ['%Y-%m-%dT%H:%M']
        if user:
            self.fields['student'].queryset = get_accessible_students(user)


class GuidanceNoteForm(forms.ModelForm):
    share_with_student = forms.BooleanField(
        required=False,
        initial=False,
        label='Share this note with the student as a recommendation',
        help_text='Unchecked by default to protect student privacy. Check this box only if you want the student to see this note and get notified — otherwise it stays a private counselor-only note.',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )

    class Meta:
        model = GuidanceNote
        fields = ['title', 'content']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
        }

    def save(self, commit=True):
        note = super().save(commit=False)
        note.is_private = not self.cleaned_data.get('share_with_student', False)
        if commit:
            note.save()
        return note
