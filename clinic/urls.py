from django.urls import path
from . import views

urlpatterns = [
    # public pages
    path('', views.index, name='index'),
    path('services/', views.services, name='services'),

    # authentication
    path('signup/', views.signup, name='signup'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # dashboards (role based)
    path('dashboard/', views.dashboard, name='dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('customer-dashboard/', views.customer_dashboard, name='customer_dashboard'),

    # administrator tools (admin role only)
    path('manage/services/', views.service_manage, name='service_manage'),
    path('manage/services/add/', views.service_add, name='service_add'),
    path('manage/services/<int:pk>/edit/', views.service_edit, name='service_edit'),
    path('manage/services/<int:pk>/delete/', views.service_delete, name='service_delete'),
    path('manage/doctors/', views.vet_manage, name='vet_manage'),
    path('manage/doctors/add/', views.vet_add, name='vet_add'),
    path('manage/doctors/<int:pk>/edit/', views.vet_edit, name='vet_edit'),
    path('manage/doctors/<int:pk>/delete/', views.vet_delete, name='vet_delete'),
    path('manage/users/add/', views.user_add, name='user_add'),
    path('manage/users/<int:pk>/edit/', views.user_edit, name='user_edit'),
    path('manage/users/<int:pk>/delete/', views.user_delete, name='user_delete'),

    # sessions and cookies (Lab 7)
    path('session-info/', views.session_info, name='session_info'),
    path('session-info/flush/', views.session_flush, name='session_flush'),
    path('session-info/clear-cookies/', views.cookie_clear, name='cookie_clear'),

    # pets (CRUD)
    path('pets/', views.pet_list, name='pet_list'),
    path('pets/add/', views.pet_add, name='pet_add'),
    path('pets/<int:pk>/edit/', views.pet_edit, name='pet_edit'),
    path('pets/<int:pk>/delete/', views.pet_delete, name='pet_delete'),

    # appointments (CRUD)
    path('appointment/', views.appointment, name='appointment'),
    path('bookings/', views.booking_list, name='booking_list'),
    path('bookings/<int:pk>/', views.booking_detail, name='booking_detail'),
    path('bookings/<int:pk>/edit/', views.booking_edit, name='booking_edit'),
    path('bookings/<int:pk>/cancel/', views.booking_cancel, name='booking_cancel'),
    path('bookings/<int:pk>/delete/', views.booking_delete, name='booking_delete'),

    # AJAX / Fetch API (JSON)
    path('api/vets/', views.api_vets, name='api_vets'),
    path('api/taken-slots/', views.api_taken_slots, name='api_taken_slots'),

    # files (upload and download)
    path('documents/', views.document_list, name='document_list'),
    path('documents/upload/', views.document_upload, name='document_upload'),
    path('documents/<int:pk>/download/', views.document_download, name='document_download'),
    path('documents/<int:pk>/delete/', views.document_delete, name='document_delete'),
]
