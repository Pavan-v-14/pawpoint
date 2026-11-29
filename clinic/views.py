import datetime

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.models import Group
from django.db import transaction
from django.db.models import Count, Min, ProtectedError, Q, RestrictedError
from django.http import FileResponse, Http404, JsonResponse
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from . import data
from .forms import (AdminAppointmentForm, AdminUserCreateForm, AdminUserEditForm, AppointmentForm, DocumentForm,
                    LoginForm, PetForm, ServiceForm, SignupForm, VetForm, VetServiceFormSet)
from .models import Appointment, Document, Pet, Service, Vet
from .roles import ADMIN, CUSTOMER, can_manage, can_manage_user, customer_only, get_role, is_admin, role_required

# Both roles may open the booking, pet and document lists. Customers see their own records; admins see
# everything and can edit or delete it, but only customers create bookings, pets and uploads.
BOOKING_ROLES = (ADMIN, CUSTOMER)


def _denied(request):
    return render(request, 'clinic/access_denied.html', status=403)


def service_payload():
    """The services as a list of dictionaries. script.js reads this to show fees and totals."""
    return [{'key': str(s.pk), 'name': s.name, 'fee': float(s.fee),
             'minutes': s.duration_minutes, 'group': s.group} for s in Service.objects.all()]


# ======================= sessions and cookies helpers =======================
def _read_last_visit(request):
    """Reads the 'last_visit' cookie. A cookie comes from the browser, so it is checked before it is used."""
    raw = request.COOKIES.get('last_visit')
    try:
        return datetime.datetime.strptime(raw, '%Y%m%d%H%M').strftime('%d %b %Y, %I:%M %p')
    except (TypeError, ValueError):
        return None


# ======================= public pages =======================
def index(request):
    min_fee = Service.objects.aggregate(m=Min('fee'))['m']
    if min_fee is not None and min_fee == int(min_fee):
        min_fee = int(min_fee)
    context = {
        'highlights': data.HIGHLIGHTS,
        'steps': data.BOOKING_STEPS,
        'featured': data.FEATURED,
        'service_count': Service.objects.count(),
        'min_fee': min_fee,
    }
    # --- session: count how many times this visitor opened the home page in this session ---
    visits = request.session.get('home_visits', 0) + 1
    request.session['home_visits'] = visits
    context['visits'] = visits
    # --- cookie: remember when the visitor was here last time (survives closing the browser) ---
    context['last_visit'] = _read_last_visit(request)         # only used for visitors who are not logged in
    # --- per-user: the logged-in user's previous login, saved in the session when they logged in ---
    context['previous_login'] = None
    context['first_login'] = False
    if request.user.is_authenticated and 'previous_login' in request.session:
        raw = request.session['previous_login']
        if raw:
            try:
                when = timezone.localtime(datetime.datetime.fromisoformat(raw))
                context['previous_login'] = when.strftime('%d %b %Y, %I:%M %p')
            except ValueError:
                pass
        else:
            context['first_login'] = True                   # the user had never logged in before
    response = render(request, 'clinic/index.html', context)
    response.set_cookie('last_visit', datetime.datetime.now().strftime('%Y%m%d%H%M'),
                        max_age=60 * 60 * 24 * 30, samesite='Lax')     # 30 days
    return response


def services(request):
    context = {
        'offers': data.OFFERS,
        'services': Service.objects.all(),              # read from the database
        'services_data': service_payload(),
        'schedule': data.VACCINE_SCHEDULE,
        'vets': Vet.objects.prefetch_related('services'),   # read from the database
        'tips': data.BEFORE_VISIT,
        'good_to_know': data.GOOD_TO_KNOW,
    }
    return render(request, 'clinic/services.html', context)


# ======================= signup, login, logout =======================
def _dashboard_for(user):
    """Name of the dashboard URL for this user's role, or None if the user has no role."""
    role = get_role(user)
    if role == ADMIN:
        return 'admin_dashboard'
    if role == CUSTOMER:
        return 'customer_dashboard'
    return None


def signup(request):
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            group, _ = Group.objects.get_or_create(name=CUSTOMER)   # every new account is a Customer
            user.groups.add(group)
            login(request, user)
            messages.success(request, f'Welcome to PawPoint, {user.username}! Your account has been created.')
            return redirect('customer_dashboard')
    else:
        form = SignupForm()
    return render(request, 'clinic/signup.html', {'form': form})


def user_login(request):
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            previous_login = user.last_login          # read it BEFORE login(), which replaces it with the current time
            login(request, user)
            request.session['previous_login'] = previous_login.isoformat() if previous_login else ''
            if form.cleaned_data.get('remember_me'):
                request.session.set_expiry(60 * 60 * 24 * 14)    # keep the session for 14 days
            else:
                request.session.set_expiry(0)                      # session ends when the browser closes
            messages.success(request, f'Welcome back, {user.username}.')

            next_url = request.GET.get('next', '')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)

            dashboard = _dashboard_for(user)
            if dashboard:
                return redirect(dashboard)
            return render(request, 'clinic/access_denied.html', status=403)   # logged in, but no role
    else:
        form = LoginForm()
    return render(request, 'clinic/login.html', {'form': form})


def user_logout(request):
    if request.method == 'POST':          # logging out changes state, so it must be a POST
        logout(request)
        messages.success(request, 'You have been logged out.')
        return redirect('login')
    return redirect('index')


# ======================= dashboards (role based) =======================
@role_required(ADMIN, CUSTOMER)
def dashboard(request):
    return redirect(_dashboard_for(request.user) or 'index')


@role_required(ADMIN)
def admin_dashboard(request):
    rows = []
    users = (get_user_model().objects
             .annotate(booking_count=Count('pets__appointments', distinct=True))
             .prefetch_related('groups').order_by('-date_joined'))
    for u in users:
        rows.append({'user': u, 'role': get_role(u) or 'No role', 'booking_count': u.booking_count,
                     'is_main': u.is_superuser,                                  # the main admin
                     'can_manage': can_manage_user(request.user, u)})
    context = {
        'rows': rows,
        'user_total': len(rows),
        'admin_total': sum(1 for r in rows if r['role'] == ADMIN),
        'customer_total': sum(1 for r in rows if r['role'] == CUSTOMER),
        'booking_total': Appointment.objects.count(),
        'pet_total': Pet.objects.count(),
        'service_total': Service.objects.count(),
        'vet_total': Vet.objects.count(),
    }
    return render(request, 'clinic/admin_dashboard.html', context)


@customer_only
def customer_dashboard(request):
    mine = Appointment.objects.filter(pet__owner=request.user).select_related('pet', 'service')
    context = {
        'pet_total': Pet.objects.filter(owner=request.user).count(),
        'booking_total': mine.count(),
        'upcoming_total': mine.filter(visit_date__gte=datetime.date.today(), status='Booked').count(),
        'latest': mine.order_by('-created_at')[:5],
    }
    return render(request, 'clinic/customer_dashboard.html', context)


# ======================= pets (CRUD) =======================
@role_required(*BOOKING_ROLES)
def pet_list(request):
    pets = Pet.objects.select_related('owner').annotate(visit_count=Count('appointments'))
    if not is_admin(request.user):
        pets = pets.filter(owner=request.user)
    return render(request, 'clinic/pet_list.html', {'pets': pets, 'see_all': is_admin(request.user)})


@customer_only
def pet_add(request):
    if request.method == 'POST':
        form = PetForm(request.POST)
        if form.is_valid():
            pet = form.save(commit=False)
            pet.owner = request.user                       # the pet belongs to whoever added it
            pet.save()
            messages.success(request, f'{pet.name} was added.')
            return redirect('pet_list')
    else:
        form = PetForm()
    return render(request, 'clinic/pet_form.html', {'form': form, 'pet': None})


@role_required(*BOOKING_ROLES)
def pet_edit(request, pk):
    pet = get_object_or_404(Pet, pk=pk)
    if not can_manage(request.user, pet):
        return _denied(request)
    if request.method == 'POST':
        form = PetForm(request.POST, instance=pet)
        if form.is_valid():
            form.save()
            messages.success(request, f'{pet.name} was updated.')
            return redirect('pet_list')
    else:
        form = PetForm(instance=pet)
    return render(request, 'clinic/pet_form.html', {'form': form, 'pet': pet})


@role_required(*BOOKING_ROLES)
def pet_delete(request, pk):
    pet = get_object_or_404(Pet, pk=pk)
    if not can_manage(request.user, pet):
        return _denied(request)
    if request.method == 'POST':
        name = pet.name
        pet.delete()                                       # its appointments are deleted too (CASCADE)
        messages.success(request, f'{name} and their appointments were deleted.')
        return redirect('pet_list')
    return render(request, 'clinic/pet_confirm_delete.html',
                  {'pet': pet, 'visit_count': pet.appointments.count()})


# ======================= appointments (CRUD) =======================
def _form_context(form, booking=None):
    return {
        'form': form,
        'booking': booking,
        'services': Service.objects.all(),
        'services_data': service_payload(),
        'bring_list': data.BRING_LIST,
    }


def _appointments_for(user):
    """Admins get every appointment. Customers only the ones for their own pets."""
    qs = Appointment.objects.select_related('pet', 'pet__owner', 'service', 'vet')
    return qs if is_admin(user) else qs.filter(pet__owner=user)


# ---------- CREATE ----------
@customer_only
def appointment(request):
    if not Pet.objects.filter(owner=request.user).exists():
        messages.info(request, 'Add your pet first, then you can book an appointment.')
        return redirect('pet_add')
    if request.method == 'POST':
        form = AppointmentForm(request.POST, user=request.user)
        if form.is_valid():
            booking = form.save()
            messages.success(request, f'Booking #{booking.pk} saved for {booking.pet.name}.')
            return redirect('booking_detail', pk=booking.pk)
    else:
        form = AppointmentForm(user=request.user)
    return render(request, 'clinic/appointment.html', _form_context(form))


# ---------- READ (list): customers see their own, admins see all ----------
@role_required(*BOOKING_ROLES)
def booking_list(request):
    base = _appointments_for(request.user)
    bookings = base
    q = request.GET.get('q', '').strip()
    service = request.GET.get('service', '')
    if q:
        bookings = bookings.filter(Q(pet__name__icontains=q) | Q(pet__owner__username__icontains=q)
                                   | Q(pet__owner__email__icontains=q))
    if service.isdigit():
        bookings = bookings.filter(service_id=int(service))
    context = {
        'bookings': bookings,
        'total': base.count(),
        'q': q,
        'selected_service': service,
        'service_choices': Service.objects.all(),
        'see_all': is_admin(request.user),
    }
    return render(request, 'clinic/booking_list.html', context)


# ---------- READ (one) ----------
@role_required(*BOOKING_ROLES)
def booking_detail(request, pk):
    booking = get_object_or_404(Appointment.objects.select_related('pet__owner', 'service', 'vet'), pk=pk)
    if not can_manage(request.user, booking):
        return _denied(request)
    return render(request, 'clinic/booking_detail.html', {'booking': booking})


# ---------- UPDATE ----------
@role_required(*BOOKING_ROLES)
def booking_edit(request, pk):
    booking = get_object_or_404(Appointment, pk=pk)
    if not can_manage(request.user, booking):
        return _denied(request)
    if not is_admin(request.user) and not booking.customer_can_change:
        messages.error(request, 'This appointment can no longer be changed because it is '
                                f'{"already over" if booking.status == "Booked" else booking.status.lower()}.')
        return redirect('booking_detail', pk=booking.pk)
    if is_admin(request.user):
        # Admins get a plain form (with the status field) instead of the customer booking form.
        if request.method == 'POST':
            form = AdminAppointmentForm(request.POST, instance=booking, user=request.user)
            if form.is_valid():
                form.save()
                messages.success(request, f'Booking #{booking.pk} updated.')
                return redirect('booking_detail', pk=booking.pk)
        else:
            form = AdminAppointmentForm(instance=booking, user=request.user)
        return render(request, 'clinic/admin_form.html', {
            'form': form, 'title': f'Edit booking #{booking.pk}', 'legend': 'Booking details',
            'submit_label': 'Save changes', 'cancel_url': 'booking_list'})
    if request.method == 'POST':
        form = AppointmentForm(request.POST, instance=booking, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, f'Booking #{booking.pk} updated.')
            return redirect('booking_detail', pk=booking.pk)
    else:
        form = AppointmentForm(instance=booking, user=request.user, initial={'terms': True})
    return render(request, 'clinic/appointment.html', _form_context(form, booking))


# ---------- CANCEL (keeps the record, frees the slot) ----------
@role_required(*BOOKING_ROLES)
def booking_cancel(request, pk):
    booking = get_object_or_404(Appointment.objects.select_related('pet', 'service', 'vet'), pk=pk)
    if not can_manage(request.user, booking):
        return _denied(request)
    allowed = booking.status == 'Booked' and (is_admin(request.user) or not booking.is_past)
    if not allowed:
        messages.error(request, 'Only an upcoming booked appointment can be cancelled.')
        return redirect('booking_detail', pk=booking.pk)
    if request.method == 'POST':
        booking.status = 'Cancelled'
        booking.save(update_fields=['status'])
        messages.success(request, f'Booking #{booking.pk} for {booking.pet.name} was cancelled.')
        return redirect('booking_detail', pk=booking.pk)
    return render(request, 'clinic/booking_cancel_confirm.html', {'booking': booking})


# ---------- DELETE (admins only: customers cancel instead, so the history is kept) ----------
@role_required(ADMIN)
def booking_delete(request, pk):
    booking = get_object_or_404(Appointment.objects.select_related('pet', 'service'), pk=pk)
    if request.method == 'POST':
        pet_name = booking.pet.name
        booking.delete()
        messages.success(request, f'Booking #{pk} for {pet_name} was deleted.')
        return redirect('booking_list')
    return render(request, 'clinic/booking_confirm_delete.html', {'booking': booking})


# ======================= file upload and download (Lab 6) =======================
@customer_only
def document_upload(request):
    if request.method == 'POST':
        form = DocumentForm(request.POST, request.FILES)      # uploaded files arrive in request.FILES
        if form.is_valid():
            document = form.save(commit=False)
            document.user = request.user
            document.save()                                   # this writes the file to MEDIA_ROOT
            messages.success(request, f'"{document.title}" was uploaded.')
            return redirect('document_list')
    else:
        form = DocumentForm()
    return render(request, 'clinic/document_upload.html', {'form': form})


@role_required(*BOOKING_ROLES)
def document_list(request):
    if is_admin(request.user):
        documents = Document.objects.select_related('user')
    else:
        documents = Document.objects.filter(user=request.user)
    return render(request, 'clinic/document_list.html',
                  {'documents': documents, 'see_all': is_admin(request.user)})


@role_required(*BOOKING_ROLES)
def document_download(request, pk):
    document = get_object_or_404(Document, pk=pk)
    if not can_manage(request.user, document):
        return _denied(request)
    try:
        handle = document.file.open('rb')
    except (FileNotFoundError, ValueError):
        raise Http404('The file is missing on the server.')
    as_attachment = request.GET.get('inline') != '1'          # ?inline=1 opens it in the browser instead
    return FileResponse(handle, as_attachment=as_attachment, filename=document.filename)


@role_required(*BOOKING_ROLES)
def document_delete(request, pk):
    document = get_object_or_404(Document, pk=pk)
    if not can_manage(request.user, document):
        return _denied(request)
    if request.method == 'POST':
        title = document.title
        document.file.delete(save=False)                      # remove the file from the disk
        document.delete()                                     # remove the database row
        messages.success(request, f'"{title}" was deleted.')
        return redirect('document_list')
    return render(request, 'clinic/document_confirm_delete.html', {'document': document})


# ======================= administrator tools =======================
# Everything below is for admins only (role_required(ADMIN)). Customers get "Access denied".
def _admin_form_page(request, form, *, title, legend, submit_label, cancel_url, formset=None, formset_title=''):
    return render(request, 'clinic/admin_form.html', {
        'form': form, 'formset': formset, 'formset_title': formset_title, 'title': title,
        'legend': legend, 'submit_label': submit_label, 'cancel_url': cancel_url})


def _confirm_delete_page(request, *, title, message, cancel_url, warning=''):
    return render(request, 'clinic/admin_confirm_delete.html', {
        'title': title, 'message': message, 'warning': warning, 'cancel_url': cancel_url})


# ---------- services ----------
@role_required(ADMIN)
def service_manage(request):
    services = Service.objects.annotate(vet_count=Count('vet_services', distinct=True),
                                        booking_count=Count('appointments', distinct=True))
    return render(request, 'clinic/service_manage.html', {'services': services})


@role_required(ADMIN)
def service_add(request):
    form = ServiceForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        service = form.save()
        messages.success(request, f'Service "{service.name}" was added.')
        return redirect('service_manage')
    return _admin_form_page(request, form, title='Add a service', legend='Service details',
                            submit_label='Add service', cancel_url='service_manage')


@role_required(ADMIN)
def service_edit(request, pk):
    service = get_object_or_404(Service, pk=pk)
    form = ServiceForm(request.POST or None, instance=service)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Service "{service.name}" was updated.')
        return redirect('service_manage')
    return _admin_form_page(request, form, title=f'Edit {service.name}', legend='Service details',
                            submit_label='Save changes', cancel_url='service_manage')


@role_required(ADMIN)
def service_delete(request, pk):
    service = get_object_or_404(Service, pk=pk)
    used = service.appointments.count()
    if request.method == 'POST':
        name = service.name
        try:
            service.delete()
        except (ProtectedError, RestrictedError):       # Appointment.service is RESTRICT, so a service with bookings cannot be removed
            messages.error(request, f'"{name}" cannot be deleted because {used} appointment(s) use it. '
                                    'Delete or change those appointments first.')
        else:
            messages.success(request, f'Service "{name}" was deleted.')
        return redirect('service_manage')
    warning = (f'{used} appointment(s) use this service, so it cannot be deleted until they are removed or changed.'
               if used else '')
    return _confirm_delete_page(request, title=f'Delete service "{service.name}"?',
                                message='This permanently removes the service from the fee list and from every doctor who performs it.',
                                warning=warning, cancel_url='service_manage')


# ---------- doctors (vets) ----------
@role_required(ADMIN)
def vet_manage(request):
    vets = Vet.objects.prefetch_related('services').annotate(booking_count=Count('appointments', distinct=True))
    return render(request, 'clinic/vet_manage.html', {'vets': vets})


def _save_vet(request, vet=None):
    """Shared by vet_add and vet_edit: the doctor's details plus the rows of the services they perform."""
    form = VetForm(request.POST or None, instance=vet)
    formset = VetServiceFormSet(request.POST or None, instance=vet or Vet())
    if request.method == 'POST' and form.is_valid():
        saved = form.save(commit=False)
        formset = VetServiceFormSet(request.POST, instance=saved)
        if formset.is_valid():
            with transaction.atomic():
                saved.save()
                formset.instance = saved
                formset.save()
            return saved, form, formset
    return None, form, formset


@role_required(ADMIN)
def vet_add(request):
    vet, form, formset = _save_vet(request)
    if vet:
        messages.success(request, f'{vet.name} was added.')
        return redirect('vet_manage')
    return _admin_form_page(request, form, formset=formset, formset_title='Services this doctor performs',
                            title='Add a doctor', legend='Doctor details', submit_label='Add doctor',
                            cancel_url='vet_manage')


@role_required(ADMIN)
def vet_edit(request, pk):
    existing = get_object_or_404(Vet, pk=pk)
    vet, form, formset = _save_vet(request, existing)
    if vet:
        messages.success(request, f'{vet.name} was updated.')
        return redirect('vet_manage')
    return _admin_form_page(request, form, formset=formset, formset_title='Services this doctor performs',
                            title=f'Edit {existing.name}', legend='Doctor details',
                            submit_label='Save changes', cancel_url='vet_manage')


@role_required(ADMIN)
def vet_delete(request, pk):
    vet = get_object_or_404(Vet, pk=pk)
    booked = vet.appointments.count()
    if request.method == 'POST':
        name = vet.name
        vet.delete()                 # their appointments stay, with the vet set to "No preference" (SET_NULL)
        messages.success(request, f'{name} was deleted.')
        return redirect('vet_manage')
    warning = f'{booked} appointment(s) with this doctor will be kept and changed to "No preference".' if booked else ''
    return _confirm_delete_page(request, title=f'Delete {vet.name}?',
                                message='This permanently removes the doctor from the clinic.',
                                warning=warning, cancel_url='vet_manage')


# ---------- users ----------
@role_required(ADMIN)
def user_add(request):
    form = AdminUserCreateForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        messages.success(request, f'User "{user.username}" was created.')
        return redirect('admin_dashboard')
    return _admin_form_page(request, form, title='Add a user', legend='Account details',
                            submit_label='Create user', cancel_url='admin_dashboard')


@role_required(ADMIN)
def user_edit(request, pk):
    target = get_object_or_404(get_user_model(), pk=pk)
    if not can_manage_user(request.user, target):
        messages.error(request, 'Only the main admin can change the main admin account.')
        return redirect('admin_dashboard')
    form = AdminUserEditForm(request.POST or None, instance=target, editing_self=(target.pk == request.user.pk))
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'User "{target.username}" was updated.')
        return redirect('admin_dashboard')
    return _admin_form_page(request, form, title=f'Edit user {target.username}', legend='Account details',
                            submit_label='Save changes', cancel_url='admin_dashboard')


@role_required(ADMIN)
def user_delete(request, pk):
    target = get_object_or_404(get_user_model(), pk=pk)
    if not can_manage_user(request.user, target):
        messages.error(request, 'Only the main admin can delete the main admin account.')
        return redirect('admin_dashboard')
    if target.pk == request.user.pk:
        messages.error(request, 'You cannot delete your own account while you are logged in.')
        return redirect('admin_dashboard')
    if request.method == 'POST':
        name = target.username
        for doc in target.documents.all():
            doc.file.delete(save=False)          # remove uploaded files from the disk too
        target.delete()                          # their pets, appointments and documents go with them (CASCADE)
        messages.success(request, f'User "{name}" and all their records were deleted.')
        return redirect('admin_dashboard')
    pets = target.pets.count()
    bookings = Appointment.objects.filter(pet__owner=target).count()
    return _confirm_delete_page(request, title=f'Delete user "{target.username}"?',
                                message='This permanently removes the account.',
                                warning=f'Their {pets} pet(s), {bookings} appointment(s) and uploaded documents will be deleted too.',
                                cancel_url='admin_dashboard')


# ======================= Lab 7: sessions and cookies =======================
# ---------- a page that shows what is stored in the session and in cookies ----------
def session_info(request):
    session = request.session
    key = session.session_key
    items = [(k, v) for k, v in session.items() if k != '_auth_user_hash']
    cookies = []
    for name, value in request.COOKIES.items():
        secret = name in (settings.SESSION_COOKIE_NAME, settings.CSRF_COOKIE_NAME)
        cookies.append((name, '(hidden)' if secret else value))
    context = {
        'session_key': (key[:6] + '...') if key else None,
        'items': items,
        'expiry_age': session.get_expiry_age(),
        'browser_close': session.get_expire_at_browser_close(),
        'engine': settings.SESSION_ENGINE,
        'cookie_name': settings.SESSION_COOKIE_NAME,
        'cookies': cookies,
    }
    return render(request, 'clinic/session_info.html', context)


@require_POST
def session_flush(request):
    request.session.flush()                    # delete all session data and log the user out
    messages.success(request, 'The session was cleared.')
    return redirect('session_info')


@require_POST
def cookie_clear(request):
    response = redirect('session_info')
    response.delete_cookie('last_visit')
    messages.success(request, 'The last-visit cookie was deleted.')
    return response


# ======================= AJAX / Fetch API =======================
@role_required(*BOOKING_ROLES)
def api_taken_slots(request):
    """Returns, as JSON, the times already taken on a date, so the booking form can hide them.
    A time is taken when the chosen pet already has a (not cancelled) visit then, or the chosen vet is booked then."""
    try:
        day = datetime.date.fromisoformat(request.GET.get('date', ''))
    except ValueError:
        return JsonResponse({'taken': []})
    taken = Appointment.objects.filter(visit_date=day)
    if request.GET.get('exclude', '').isdigit():
        taken = taken.exclude(pk=int(request.GET['exclude']))       # the booking being edited does not block itself
    clash = Q(pk__in=[])
    pet_id, vet_id = request.GET.get('pet', ''), request.GET.get('vet', '')
    if pet_id.isdigit():
        pets = Pet.objects.filter(pk=int(pet_id))
        if not is_admin(request.user):
            pets = pets.filter(owner=request.user)
        if pets.exists():
            clash |= Q(pet_id=int(pet_id)) & ~Q(status='Cancelled')
    if vet_id.isdigit():
        clash |= Q(vet_id=int(vet_id)) & ~Q(status='Cancelled')
    times = {t.strftime('%H:%M:%S') for t in taken.filter(clash).values_list('visit_time', flat=True)}
    return JsonResponse({'taken': sorted(times)})



@role_required(*BOOKING_ROLES)
def api_vets(request):
    """Returns, as JSON, the vets who perform a service. The booking form calls this with fetch()
    when the visitor picks a service, so the vet list updates without reloading the page."""
    service_id = request.GET.get('service', '')
    vets = Vet.objects.all()
    restricted = False
    if service_id.isdigit():
        assigned = Vet.objects.filter(vet_services__service_id=int(service_id)).distinct()
        if assigned.exists():
            vets = assigned
            restricted = True
    return JsonResponse({
        'restricted': restricted,
        'vets': [{'id': v.pk, 'name': v.name, 'speciality': v.speciality} for v in vets],
    })
