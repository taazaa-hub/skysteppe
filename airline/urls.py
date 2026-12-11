from django.urls import path

from . import views

app_name = 'airline'

urlpatterns = [
    path('', views.index, name='index'),
    path('flights/', views.FlightListView.as_view(), name='flights'),
    path('destinations/', views.DestinationListView.as_view(), name='destinations'),
    path('destinations/<slug:slug>/', views.DestinationDetailView.as_view(), name='destination_detail'),
    path('packages/', views.PackageListView.as_view(), name='packages'),
    path('packages/<slug:slug>/', views.package_detail, name='package_detail'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),

    # Захиалгын CRUD
    path('bookings/', views.BookingListView.as_view(), name='booking_list'),
    path('bookings/new/', views.BookingCreateView.as_view(), name='booking_create'),
    path('bookings/<int:pk>/edit/', views.BookingUpdateView.as_view(), name='booking_update'),
    path('bookings/<int:pk>/delete/', views.BookingDeleteView.as_view(), name='booking_delete'),

    # Хэрэглэгч
    path('signup/', views.signup, name='signup'),

    # Хиймэл оюун
    path('ai/', views.ai_chat, name='ai_chat'),
    path('ai/ask/', views.ai_ask, name='ai_ask'),
    path('ai/clear/', views.ai_clear, name='ai_clear'),
]
