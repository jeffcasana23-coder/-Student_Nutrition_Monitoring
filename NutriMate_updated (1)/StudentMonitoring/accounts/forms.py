from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm, SetPasswordForm, UserCreationForm

from accounts.models import User

try:
    from captcha.fields import ReCaptchaField
    from captcha.widgets import ReCaptchaV2Checkbox
    RECAPTCHA_AVAILABLE = True
except ImportError:
    try:
        from django_recaptcha.fields import ReCaptchaField
        from django_recaptcha.widgets import ReCaptchaV2Checkbox
        RECAPTCHA_AVAILABLE = True
    except ImportError:
        RECAPTCHA_AVAILABLE = False


PRIVATE_TEXT_INPUT_ATTRS = {
    'autocomplete': 'off',
    'autocapitalize': 'none',
    'autocorrect': 'off',
    'spellcheck': 'false',
}

PRIVATE_PASSWORD_INPUT_ATTRS = {
    'autocomplete': 'off',
    'autocapitalize': 'none',
    'autocorrect': 'off',
    'spellcheck': 'false',
    'data-lpignore': 'true',
    'data-1p-ignore': 'true',
    'data-bwignore': 'true',
}


def apply_private_password_attrs(field):
    field.widget.attrs.update(PRIVATE_PASSWORD_INPUT_ATTRS)
    field.widget.attrs['class'] = 'form-control password-input'


class LoginForm(AuthenticationForm):
    remember_me = forms.BooleanField(required=False, initial=False, label='Remember me')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Username',
            **PRIVATE_TEXT_INPUT_ATTRS,
        })
        self.fields['password'].widget.attrs.update({
            'placeholder': 'Password',
        })
        apply_private_password_attrs(self.fields['password'])
        self.fields['remember_me'].widget.attrs.update({'class': 'form-check-input'})
        if RECAPTCHA_AVAILABLE and getattr(settings, 'RECAPTCHA_ENABLED', True):
            self.fields['captcha'] = ReCaptchaField(widget=ReCaptchaV2Checkbox)


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    terms_agreed = forms.BooleanField(
        required=True,
        label='I agree to the Data Privacy Act of 2012 (RA 10173)',
    )

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if hasattr(field.widget, 'attrs'):
                field.widget.attrs.setdefault('class', 'form-control')
        for name in ('password1', 'password2'):
            if name in self.fields:
                apply_private_password_attrs(self.fields[name])
        self.fields['terms_agreed'].widget.attrs.update({'class': 'form-check-input'})
        if RECAPTCHA_AVAILABLE and getattr(settings, 'RECAPTCHA_ENABLED', True):
            self.fields['captcha'] = ReCaptchaField(widget=ReCaptchaV2Checkbox)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.role = User.ROLE_STUDENT
        if commit:
            user.save()
        return user


class FaceLoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username',
            **PRIVATE_TEXT_INPUT_ATTRS,
        }),
    )


class PrivatePasswordResetForm(PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].widget.attrs.update({
            'class': 'form-control',
            'autocomplete': 'off',
            'autocapitalize': 'none',
            'autocorrect': 'off',
            'spellcheck': 'false',
        })


class PrivateSetPasswordForm(SetPasswordForm):
    def __init__(self, user, *args, **kwargs):
        super().__init__(user, *args, **kwargs)
        for name in ('new_password1', 'new_password2'):
            if name in self.fields:
                apply_private_password_attrs(self.fields[name])
