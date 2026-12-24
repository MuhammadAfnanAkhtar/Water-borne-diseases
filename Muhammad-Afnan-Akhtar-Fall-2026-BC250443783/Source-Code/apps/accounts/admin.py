from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class PlatformUserAdmin(UserAdmin):
    list_display = ("username", "get_full_name", "role", "district", "facility", "is_active")
    list_filter = ("role", "is_active", "is_demo")
    fieldsets = UserAdmin.fieldsets + (("Platform", {"fields": ("role", "phone", "designation", "district", "facility", "is_demo")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Platform", {"fields": ("role", "district", "facility")}),)
