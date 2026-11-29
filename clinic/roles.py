"""Role based access control, using Django's built-in Groups.

Two roles:  Admin    (group 'Admin', or any superuser)
            Customer (group 'Customer')
"""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect, render

ADMIN = 'Admin'
CUSTOMER = 'Customer'


def group_names(user):
    return {g.name for g in user.groups.all()}


def has_role(user, role):
    """Superusers pass every role check, like in the lab handout."""
    return user.is_authenticated and (user.is_superuser or role in group_names(user))


def is_admin(user):
    return has_role(user, ADMIN)


def get_role(user):
    """The name shown in the page header: 'Admin', 'Customer' or None."""
    if not user.is_authenticated:
        return None
    names = group_names(user)
    if user.is_superuser or ADMIN in names:
        return ADMIN
    if CUSTOMER in names:
        return CUSTOMER
    return None


def role_required(*roles):
    """Decorator: only users with one of these roles may open the view.
    Not logged in -> sent to the login page.  Wrong role -> 'Access denied' (HTTP 403)."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if any(has_role(request.user, r) for r in roles):
                return view_func(request, *args, **kwargs)
            return render(request, 'clinic/access_denied.html', status=403)
        return wrapper
    return decorator


def can_manage(user, obj):
    """Admins can manage everything. Customers only what belongs to them.
    Pet, Appointment and Document all have an 'owner_user_id' property."""
    return is_admin(user) or obj.owner_user_id == user.id

def can_manage_user(actor, target):
    """The main admin (a superuser) is protected: other admins cannot edit, demote or delete a superuser."""
    return actor.is_superuser or not target.is_superuser


def is_customer(user):
    """True only for real customers. Unlike has_role(), a superuser/admin is NOT a customer."""
    return get_role(user) == CUSTOMER


def customer_only(view_func):
    """Decorator for the user-facing features (book an appointment, add a pet, upload a document,
    the customer dashboard). Admins do not use these: they are sent to their own dashboard."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if is_admin(request.user):
            messages.info(request, 'That page is for customers. Administrators manage the clinic from here.')
            return redirect('admin_dashboard')
        if is_customer(request.user):
            return view_func(request, *args, **kwargs)
        return render(request, 'clinic/access_denied.html', status=403)
    return wrapper
