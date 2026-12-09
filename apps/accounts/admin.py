from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CercoUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("e-cerco", {"fields": ("phone", "role", "is_private")}),)
    list_display = ("username", "email", "phone", "role", "is_active")
    list_filter = UserAdmin.list_filter + ("role",)
