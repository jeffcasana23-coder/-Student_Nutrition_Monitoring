from django.db import models


class BluetoothDevice(models.Model):
    TYPE_SCALE = 'scale'
    TYPE_BAND = 'fitness_band'
    TYPE_WATCH = 'smart_watch'

    TYPE_CHOICES = [
        (TYPE_SCALE, 'Smart Scale'),
        (TYPE_BAND, 'Fitness Band'),
        (TYPE_WATCH, 'Smart Watch'),
    ]

    student = models.ForeignKey(
        'students.Student', on_delete=models.CASCADE, related_name='bluetooth_devices',
    )
    name = models.CharField(max_length=100)
    device_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TYPE_BAND)
    mac_address = models.CharField(max_length=100, blank=True)
    is_simulated = models.BooleanField(default=False)
    is_connected = models.BooleanField(default=False)
    last_sync = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-last_sync', '-created_at']

    def __str__(self):
        return f'{self.name} ({self.get_device_type_display()})'
