from django.contrib import admin

from .models import Room, RoomCategory

admin.site.register(RoomCategory)
admin.site.register(Room)
