from django.contrib import admin

from .models import BarberProfile, DeviceToken, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('email', 'first_name', 'last_name', 'role', 'is_active', 'is_staff', 'clerk_id')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('email', 'clerk_id', 'first_name', 'last_name')
    readonly_fields = ('id', 'clerk_id')


admin.site.register(BarberProfile)
admin.site.register(DeviceToken)
