import json

from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.services.audit_service import log_audit
from bluetooth.models import BluetoothDevice
from core.mixins import role_required
from students.models import HealthRecord, Student


@role_required('student')
def devices_view(request):
    profile, _ = Student.objects.get_or_create(user=request.user)
    devices = profile.bluetooth_devices.filter(is_simulated=False)
    recent_records = profile.health_records.all()[:10]

    return render(request, 'bluetooth/devices.html', {
        'devices': devices,
        'recent_records': recent_records,
        'sidebar_role': 'student',
        'active_page': 'devices',
    })


@role_required('student')
@require_POST
def live_sync_view(request):
    """Save a reading pushed from the browser's real Web Bluetooth connection.

    This is hit by JS (bluetooth_live.js) after the student's browser pairs
    directly with a real BLE device through Web Bluetooth. A paired device is
    always registered; health records are created only when the device exposes
    a supported measurement such as the standard Heart Rate service.
    """
    profile, _ = Student.objects.get_or_create(user=request.user)

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'ok': False, 'error': 'Invalid request body.'}, status=400)

    device_id = str(payload.get('device_id') or '').strip()
    device_name = str(payload.get('device_name') or 'Bluetooth Device').strip()[:100] or 'Bluetooth Device'
    device_type = payload.get('device_type') or BluetoothDevice.TYPE_WATCH
    if device_type not in dict(BluetoothDevice.TYPE_CHOICES):
        device_type = BluetoothDevice.TYPE_WATCH

    if not device_id:
        return JsonResponse({'ok': False, 'error': 'Missing device identifier from the browser.'}, status=400)

    device, created = BluetoothDevice.objects.get_or_create(
        student=profile,
        mac_address=device_id,
        defaults={
            'name': device_name,
            'device_type': device_type,
            'is_simulated': False,
            'is_connected': True,
        },
    )
    if not created:
        device.name = device_name
        device.device_type = device_type
        device.is_simulated = False
        device.is_connected = True

    device.last_sync = timezone.now()
    device.save(update_fields=['name', 'device_type', 'is_simulated', 'is_connected', 'last_sync'])

    record = None
    heart_rate = payload.get('heart_rate')
    try:
        heart_rate = int(heart_rate) if heart_rate is not None else None
    except (TypeError, ValueError):
        heart_rate = None

    battery_level = payload.get('battery_level')
    try:
        battery_level = int(battery_level) if battery_level is not None else None
    except (TypeError, ValueError):
        battery_level = None

    if heart_rate:
        notes = f'Live reading from {device_name} via Web Bluetooth (real device)'
        if battery_level is not None:
            notes += f' — battery {battery_level}%'
        record = HealthRecord.objects.create(
            student=profile,
            heart_rate=heart_rate,
            source='bluetooth_live',
            notes=notes,
        )

    log_audit(request, 'bluetooth_device_paired', 'BluetoothDevice', device.pk, {
        'device_name': device.name,
        'device_type': device.device_type,
        'heart_rate_saved': bool(record),
        'battery_level': battery_level,
    })

    return JsonResponse({
        'ok': True,
        'device_id': device.pk,
        'record_id': record.pk if record else None,
        'last_sync': device.last_sync.isoformat(),
    })
