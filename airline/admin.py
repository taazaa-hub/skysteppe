from django.contrib import admin

from .models import Booking, ChatMessage, ContactMessage, Destination, Flight, TravelPackage


class FlightInline(admin.TabularInline):
    model = Flight
    extra = 0


@admin.register(Destination)
class DestinationAdmin(admin.ModelAdmin):
    list_display = ('city', 'country', 'airport_code', 'tags', 'price', 'is_featured')
    list_filter = ('country', 'is_featured')
    list_editable = ('is_featured',)
    search_fields = ('city', 'country', 'airport_code', 'tags')
    prepopulated_fields = {'slug': ('airport_code',)}
    inlines = [FlightInline]


@admin.register(Flight)
class FlightAdmin(admin.ModelAdmin):
    list_display = ('code', 'origin', 'destination', 'departure_time', 'arrival_time', 'days', 'price')
    list_filter = ('destination',)
    search_fields = ('code', 'destination__city')


@admin.register(TravelPackage)
class TravelPackageAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'nights', 'featured', 'start_date')
    list_filter = ('featured',)
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}
    filter_horizontal = ('destinations',)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'flight', 'travel_date', 'passengers', 'seat_class', 'user', 'created_at')
    list_filter = ('seat_class', 'travel_date')
    search_fields = ('full_name', 'phone', 'flight__code')
    date_hierarchy = 'travel_date'


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'created_at')
    search_fields = ('name', 'email', 'message')
    readonly_fields = ('created_at',)


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('question', 'user', 'is_error', 'created_at')
    list_filter = ('is_error',)
    search_fields = ('question', 'answer')
    readonly_fields = ('created_at',)
