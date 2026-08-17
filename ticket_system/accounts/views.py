from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.contrib.auth.hashers import make_password
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse

from .decorators import admin_required
from .forms import SignUpForm, LoginForm, ProfileForm, AdminUserForm, DepartmentForm
from .models import User, Department


# ---------------------------------------------------------------------
# AUTHENTICATION
# ---------------------------------------------------------------------
def signup_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:index')
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Account created successfully. Please login.')
            return redirect('accounts:login')
    else:
        form = SignUpForm()
    return render(request, 'accounts/signup.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:index')
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            try:
                user_obj = User.objects.get(email__iexact=email)
            except User.DoesNotExist:
                user_obj = None
            user = authenticate(request, username=user_obj.username, password=password) if user_obj else None
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
                return redirect('dashboard:index')
            messages.error(request, 'Invalid email or password.')
    else:
        form = LoginForm()
    return render(request, 'accounts/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('accounts:login')


def forgot_password_view(request):
    """Simple 'forgot password' placeholder — resets are performed by Admin (Reset Password feature)."""
    if request.method == 'POST':
        messages.info(request, 'Please contact your Admin to reset your password.')
        return redirect('accounts:login')
    return render(request, 'accounts/forgot_password.html')


# ---------------------------------------------------------------------
# PROFILE
# ---------------------------------------------------------------------
@login_required
def profile_view(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=request.user)
    return render(request, 'accounts/profile.html', {'form': form})


@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = PasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Password changed successfully.')
            return redirect('accounts:profile')
    else:
        form = PasswordChangeForm(user=request.user)
    for field in form.fields.values():
        field.widget.attrs.update({'class': 'form-control'})
    return render(request, 'accounts/change_password.html', {'form': form})


# ---------------------------------------------------------------------
# ADMIN: USER MANAGEMENT
# ---------------------------------------------------------------------
@login_required
@admin_required
def user_list_view(request):
    users = User.objects.select_related('department').exclude(id=request.user.id).order_by('-date_joined')
    role = request.GET.get('role')
    if role:
        users = users.filter(role=role)
    return render(request, 'accounts/user_list.html', {'users': users, 'selected_role': role})


@login_required
@admin_required
def user_create_view(request):
    if request.method == 'POST':
        form = AdminUserForm(request.POST)
        if form.is_valid():
            pwd = form.cleaned_data.get('password') or 'Welcome@123'
            user = form.save(commit=False)
            user.password = make_password(pwd)
            user.save()
            messages.success(request, f'User "{user.username}" created successfully.')
            return redirect('accounts:user_list')
    else:
        form = AdminUserForm()
    return render(request, 'accounts/user_form.html', {'form': form, 'title': 'Create User'})


@login_required
@admin_required
def user_edit_view(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        form = AdminUserForm(request.POST, instance=user_obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'User updated successfully.')
            return redirect('accounts:user_list')
    else:
        form = AdminUserForm(instance=user_obj)
    return render(request, 'accounts/user_form.html', {'form': form, 'title': 'Edit User'})


@login_required
@admin_required
def user_delete_view(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        user_obj.delete()
        messages.success(request, 'User deleted successfully.')
        return redirect('accounts:user_list')
    return render(request, 'accounts/user_confirm_delete.html', {'user_obj': user_obj})


@login_required
@admin_required
def user_reset_password_view(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        new_password = request.POST.get('new_password') or 'Welcome@123'
        try:
            validate_password(new_password, user_obj)
        except ValidationError as e:
            messages.error(request, ' '.join(e.messages))
            return redirect('accounts:user_reset_password', pk=pk)
        user_obj.set_password(new_password)
        user_obj.save()
        messages.success(request, f'Password for "{user_obj.username}" has been reset.')
        return redirect('accounts:user_list')
    return render(request, 'accounts/user_reset_password.html', {'user_obj': user_obj})


# ---------------------------------------------------------------------
# ADMIN: DEPARTMENT MANAGEMENT
# ---------------------------------------------------------------------
@login_required
@admin_required
def department_list_view(request):
    departments = Department.objects.all()
    return render(request, 'accounts/department_list.html', {'departments': departments})


@login_required
@admin_required
def department_create_view(request):
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Department created successfully.')
            return redirect('accounts:department_list')
    else:
        form = DepartmentForm()
    return render(request, 'accounts/department_form.html', {'form': form, 'title': 'Add Department'})


@login_required
@admin_required
def department_edit_view(request, pk):
    department = get_object_or_404(Department, pk=pk)
    if request.method == 'POST':
        form = DepartmentForm(request.POST, instance=department)
        if form.is_valid():
            form.save()
            messages.success(request, 'Department updated successfully.')
            return redirect('accounts:department_list')
    else:
        form = DepartmentForm(instance=department)
    return render(request, 'accounts/department_form.html', {'form': form, 'title': 'Edit Department'})


@login_required
@admin_required
def department_delete_view(request, pk):
    department = get_object_or_404(Department, pk=pk)
    if request.method == 'POST':
        department.delete()
        messages.success(request, 'Department deleted successfully.')
        return redirect('accounts:department_list')
    return render(request, 'accounts/department_confirm_delete.html', {'department': department})
