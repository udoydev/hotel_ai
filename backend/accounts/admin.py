from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class HotelUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("HotelAI", {"fields": ("role", "phone_number", "preferences")}),)
    list_display = ("username", "email", "role", "is_active")
    list_filter = ("role", "is_active")
