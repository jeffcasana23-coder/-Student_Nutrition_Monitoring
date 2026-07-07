from django.contrib import admin

from bluetooth.models import BluetoothDevice


@admin.register(BluetoothDevice)
class BluetoothDeviceAdmin(admin.ModelAdmin):
    list_display = ('name', 'student', 'device_type', 'is_connected', 'last_sync')
    list_filter = ('device_type', 'is_connected')
