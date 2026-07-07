# TODO

## Recaptcha + Terms of Service integration

- [x] Add Terms acceptance fields to `accounts.models.User`.
- [x] Add `terms_agreed` checkbox to `accounts.forms.RegistrationForm` with required validation.
- [x] Update `templates/accounts/register.html` to show Terms checkbox + links.

- [x] Add a Terms page template `templates/accounts/terms.html`.
- [x] Add `accounts/views.terms` view and route `/accounts/terms/`.
- [x] Add registration acceptance saving logic (ensure DB fields are populated).

- [x] Run migrations and do a quick manual test of registration + login.



