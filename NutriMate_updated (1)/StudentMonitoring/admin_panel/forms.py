from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.password_validation import validate_password

from accounts.models import User
from students.models import GuidanceCounselor, Student

import uuid


def _add_form_control_classes(form):
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, forms.CheckboxInput):
            widget.attrs.setdefault('class', 'form-check-input')
        elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
            widget.attrs.setdefault('class', 'form-select')
        else:
            widget.attrs.setdefault('class', 'form-control')


class AdminUserCreateForm(UserCreationForm):
    """Creates the login account. The role itself is set by the view based on
    which "Add Student" / "Add Counselor" action the admin used — it's not a
    field here, so an admin can't accidentally create the wrong account type."""

    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_form_control_classes(self)

    def clean_email(self):
        email = self.cleaned_data['email']
        if email and User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('A user with this email already exists.')
        return email


class AdminUserEditForm(forms.ModelForm):
    """Edits the login account. Password change is optional — leave both
    fields blank to keep the current password. is_active is deliberately not
    here; it's handled by the dedicated activate/deactivate action so that
    change is always an explicit, separately-logged step."""

    new_password1 = forms.CharField(
        required=False, widget=forms.PasswordInput, label='New password',
        help_text='Leave both password fields blank to keep the current password.',
    )
    new_password2 = forms.CharField(
        required=False, widget=forms.PasswordInput, label='Confirm new password',
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_form_control_classes(self)

    def clean_email(self):
        email = self.cleaned_data['email']
        if email and User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('A user with this email already exists.')
        return email

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get('new_password1'), cleaned.get('new_password2')
        if p1 or p2:
            if p1 != p2:
                self.add_error('new_password2', "The two password fields didn't match.")
            else:
                try:
                    validate_password(p1, user=self.instance)
                except forms.ValidationError as exc:
                    self.add_error('new_password1', exc)
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        new_password = self.cleaned_data.get('new_password1')
        password_changed = bool(new_password)
        if password_changed:
            user.set_password(new_password)
        if commit:
            user.save()
        return user, password_changed


class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = [
            'student_id', 'date_of_birth', 'gender', 'grade', 'section',
            'height_cm', 'weight_kg', 'blood_type', 'activity_level',
            'health_conditions', 'allergies', 'dietary_preferences',
            'guardian_name', 'guardian_phone', 'emergency_contact', 'emergency_phone',
            'assigned_counselor',
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'health_conditions': forms.Textarea(attrs={'rows': 2}),
            'allergies': forms.Textarea(attrs={'rows': 2}),
            'dietary_preferences': forms.Textarea(attrs={'rows': 2}),
        }
        help_texts = {
            'student_id': 'Leave blank to auto-generate one from the account ID.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_form_control_classes(self)
        self.fields['student_id'].required = False
        self.fields['assigned_counselor'].required = False
        self.fields['assigned_counselor'].queryset = GuidanceCounselor.objects.select_related('user').order_by(
            'user__first_name', 'user__last_name',
        )
        self.fields['assigned_counselor'].label_from_instance = (
            lambda c: c.user.get_full_name() or c.user.username
        )

    def clean_student_id(self):
        # A blank student_id here doesn't mean "no ID" in the database — this
        # field is unique, so two blank submissions in a row would collide.
        # Stand in with a unique placeholder; the view swaps in the real
        # STU-<account id> value once the account has been saved and has an id.
        value = self.cleaned_data.get('student_id', '').strip()
        self._student_id_was_blank = not value
        if not value:
            return f'_p{uuid.uuid4().hex[:10]}'
        return value


class CounselorProfileForm(forms.ModelForm):
    class Meta:
        model = GuidanceCounselor
        fields = ['employee_id', 'department', 'specialization', 'office_location', 'bio']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
        }
        help_texts = {
            'employee_id': 'Leave blank to auto-generate one from the account ID.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_form_control_classes(self)
        self.fields['employee_id'].required = False

    def clean_employee_id(self):
        value = self.cleaned_data.get('employee_id', '').strip()
        self._employee_id_was_blank = not value
        if not value:
            return f'_p{uuid.uuid4().hex[:10]}'
        return value
