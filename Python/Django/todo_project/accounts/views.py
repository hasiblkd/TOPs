"""Authentication, registration, and profile/settings views."""

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from tasks.models import Category
from .forms import (
    ProfileUpdateForm,
    StyledPasswordChangeForm,
    UserLoginForm,
    UserRegisterForm,
)


def register_view(request):
    """Register a new user, seed starter categories, and sign them in."""
    if request.user.is_authenticated:
        return redirect('tasks:dashboard')

    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            Category.seed_defaults_for_user(user)
            login(request, user)
            messages.success(
                request,
                f'Welcome, {user.first_name or user.username}! Your workspace is ready.',
            )
            return redirect('tasks:dashboard')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = UserRegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    """Authenticate an existing user and redirect to their dashboard."""
    if request.user.is_authenticated:
        return redirect('tasks:dashboard')

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if not form.cleaned_data.get('remember_me'):
                request.session.set_expiry(0)
            else:
                request.session.set_expiry(1209600)

            messages.success(
                request,
                f'Welcome back, {user.first_name or user.username}!',
            )
            if next_url and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}
            ):
                return redirect(next_url)
            return redirect('tasks:dashboard')
        messages.error(request, 'Invalid username or password.')
    else:
        form = UserLoginForm(request)

    return render(
        request,
        'accounts/login.html',
        {'form': form, 'next': next_url},
    )


@login_required
@require_POST
def logout_view(request):
    """Log out the current user safely via POST."""
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('accounts:login')


@login_required
def settings_view(request):
    """Allow users to update profile details and change their password."""
    profile_form = ProfileUpdateForm(instance=request.user)
    password_form = StyledPasswordChangeForm(user=request.user)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'profile':
            profile_form = ProfileUpdateForm(request.POST, instance=request.user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, 'Profile details updated successfully.')
                return redirect('accounts:settings')
            messages.error(request, 'Please fix the errors in your profile details.')
        elif action == 'password':
            password_form = StyledPasswordChangeForm(
                user=request.user, data=request.POST
            )
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Your password has been updated.')
                return redirect('accounts:settings')
            messages.error(request, 'Please fix the errors in the password form.')

    return render(
        request,
        'accounts/settings.html',
        {
            'profile_form': profile_form,
            'password_form': password_form,
            'active_nav': 'settings',
        },
    )
