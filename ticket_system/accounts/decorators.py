from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect


def admin_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_admin_role:
            messages.error(request, 'You do not have permission to access that page.')
            return redirect('dashboard:index')
        return view_func(request, *args, **kwargs)
    return _wrapped


def developer_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated or not (request.user.is_developer_role or request.user.is_admin_role):
            messages.error(request, 'You do not have permission to access that page.')
            return redirect('dashboard:index')
        return view_func(request, *args, **kwargs)
    return _wrapped
