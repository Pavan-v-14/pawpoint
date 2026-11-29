from .data import ADMIN_NAV_LINKS, CLINIC, HOURS, NAV_LINKS
from .roles import ADMIN, get_role


def clinic_info(request):
    """Makes these values available in every template without passing them from each view."""
    role = get_role(request.user)
    return {
        'clinic': CLINIC,
        'hours': HOURS,
        'nav_links': ADMIN_NAV_LINKS if role == ADMIN else NAV_LINKS,   # admins get their own menu
        'user_role': role,                                              # 'Admin', 'Customer' or None
        'is_admin_user': role == ADMIN,
    }
