from django.contrib.auth import authenticate, login

from accounts.models import LoginHistory, User


def get_client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def log_login_attempt(request, username, success, user=None, method=LoginHistory.METHOD_PASSWORD):
    LoginHistory.objects.create(
        user=user,
        username_attempted=username,
        login_method=method,
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
        success=success,
    )


def authenticate_and_login(request, username, password, remember_me=False):
    user = authenticate(request, username=username, password=password)
    if user is None:
        log_login_attempt(request, username, success=False)
        return None

    if remember_me:
        request.session.set_expiry(60 * 60 * 24 * 30)
    else:
        request.session.set_expiry(0)

    login(request, user)
    log_login_attempt(request, username, success=True, user=user)
    return user


def get_role_redirect_url(user):
    if user.role == User.ROLE_ADMIN:
        return 'admin_dashboard'
    if user.role == User.ROLE_COUNSELOR:
        return 'guidance:dashboard'
    return 'student_dashboard'
