// NutriMate real Web Bluetooth device connection.
//
// This talks directly to hardware through navigator.bluetooth.requestDevice().
// It can register any browser-pairable BLE device and can save heart-rate
// readings when the device exposes the standard Heart Rate service.

(function () {
    function getCsrfToken() {
        const match = document.cookie.match(/(^|;)\s*csrftoken=([^;]+)/);
        return match ? decodeURIComponent(match[2]) : '';
    }

    function parseHeartRate(value) {
        const flags = value.getUint8(0);
        const is16Bit = flags & 0x1;
        return is16Bit ? value.getUint16(1, true) : value.getUint8(1);
    }

    function guessDeviceType(deviceName) {
        const name = (deviceName || '').toLowerCase();
        if (name.includes('scale')) return 'scale';
        if (name.includes('watch')) return 'smart_watch';
        return 'fitness_band';
    }

    document.addEventListener('DOMContentLoaded', function () {
        const btnConnect = document.getElementById('btnConnectBluetooth');
        const btnDisconnect = document.getElementById('btnDisconnectBluetooth');
        const btnSave = document.getElementById('btnSaveLiveReading');
        const pairMode = document.getElementById('bluetoothPairMode');
        const unsupportedNotice = document.getElementById('bluetoothUnsupported');
        const livePanel = document.getElementById('liveDevicePanel');
        const liveDeviceName = document.getElementById('liveDeviceName');
        const liveHeartRate = document.getElementById('liveHeartRate');
        const liveBatteryRow = document.getElementById('liveBatteryRow');
        const liveBatteryValue = document.getElementById('liveBatteryValue');
        const statusPill = document.getElementById('liveStatusPill');

        if (!btnConnect) return;

        if (!navigator.bluetooth) {
            btnConnect.disabled = true;
            if (unsupportedNotice) unsupportedNotice.classList.remove('d-none');
            return;
        }

        let currentDevice = null;
        let latestHeartRate = null;
        let latestBattery = null;

        function setStatus(text, isLive) {
            if (!statusPill) return;
            statusPill.textContent = text;
            statusPill.classList.remove('status-muted', 'status-normal');
            statusPill.classList.add(isLive ? 'status-normal' : 'status-muted');
        }

        function setHeartRateDisplay(value) {
            if (liveHeartRate) liveHeartRate.textContent = value || '--';
        }

        function onDisconnected() {
            setStatus('Disconnected', false);
            if (btnDisconnect) btnDisconnect.classList.add('d-none');
            if (typeof showToast === 'function') {
                showToast('Bluetooth device disconnected.', 'error');
            }
        }

        async function readBattery(server) {
            try {
                const battService = await server.getPrimaryService('battery_service');
                const battChar = await battService.getCharacteristic('battery_level');
                const battValue = await battChar.readValue();
                latestBattery = battValue.getUint8(0);
                if (liveBatteryValue) liveBatteryValue.textContent = latestBattery + '%';
                if (liveBatteryRow) liveBatteryRow.classList.remove('d-none');
            } catch (err) {
                latestBattery = null;
                if (liveBatteryRow) liveBatteryRow.classList.add('d-none');
            }
        }

        async function startHeartRateIfAvailable(server) {
            try {
                const hrService = await server.getPrimaryService('heart_rate');
                const hrChar = await hrService.getCharacteristic('heart_rate_measurement');
                await hrChar.startNotifications();
                hrChar.addEventListener('characteristicvaluechanged', function (event) {
                    latestHeartRate = parseHeartRate(event.target.value);
                    setHeartRateDisplay(latestHeartRate);
                });
                return true;
            } catch (err) {
                latestHeartRate = null;
                setHeartRateDisplay('--');
                return false;
            }
        }

        btnConnect.addEventListener('click', async function () {
            try {
                const mode = pairMode ? pairMode.value : 'heart_rate';
                const requestOptions = mode === 'nearby'
                    ? {
                        acceptAllDevices: true,
                        optionalServices: ['heart_rate', 'battery_service', 'device_information'],
                    }
                    : {
                        filters: [{ services: ['heart_rate'] }],
                        optionalServices: ['battery_service', 'device_information'],
                    };

                const device = await navigator.bluetooth.requestDevice(requestOptions);
                currentDevice = device;
                latestHeartRate = null;
                latestBattery = null;
                setHeartRateDisplay('--');

                device.addEventListener('gattserverdisconnected', onDisconnected);
                const server = await device.gatt.connect();
                const hasHeartRate = await startHeartRateIfAvailable(server);
                await readBattery(server);

                if (liveDeviceName) liveDeviceName.textContent = device.name || 'Bluetooth Device';
                setStatus('Connected', true);
                if (livePanel) livePanel.classList.remove('d-none');
                if (btnDisconnect) btnDisconnect.classList.remove('d-none');
                btnConnect.innerHTML = '<i class="bi bi-bluetooth"></i> Reconnect';

                if (typeof showToast === 'function') {
                    const suffix = hasHeartRate ? ' Heart-rate reading is active.' : ' Device paired; no heart-rate service found.';
                    showToast('Bluetooth device connected: ' + (device.name || 'device') + '.' + suffix, 'success');
                }
            } catch (err) {
                if (err && err.name === 'NotFoundError') return;
                if (typeof showToast === 'function') {
                    showToast('Could not connect to a Bluetooth device: ' + (err.message || err), 'error');
                } else {
                    alert('Could not connect to a Bluetooth device: ' + (err.message || err));
                }
            }
        });

        if (btnDisconnect) {
            btnDisconnect.addEventListener('click', function () {
                if (currentDevice && currentDevice.gatt.connected) {
                    currentDevice.gatt.disconnect();
                }
                if (livePanel) livePanel.classList.add('d-none');
                btnDisconnect.classList.add('d-none');
                btnConnect.innerHTML = '<i class="bi bi-bluetooth"></i> Pair Device';
                setStatus('Not connected', false);
            });
        }

        if (btnSave) {
            btnSave.addEventListener('click', function () {
                if (!currentDevice) return;
                btnSave.disabled = true;

                fetch(window.BLUETOOTH_LIVE_SYNC_URL, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCsrfToken(),
                    },
                    body: JSON.stringify({
                        device_id: currentDevice.id,
                        device_name: currentDevice.name || 'Bluetooth Device',
                        device_type: guessDeviceType(currentDevice.name),
                        heart_rate: latestHeartRate,
                        battery_level: latestBattery,
                    }),
                })
                    .then(function (resp) { return resp.json(); })
                    .then(function (data) {
                        btnSave.disabled = false;
                        if (data.ok) {
                            if (typeof showToast === 'function') {
                                showToast(latestHeartRate ? 'Reading saved to your health records.' : 'Device saved to your paired devices.', 'success');
                            }
                            setTimeout(function () { window.location.reload(); }, 900);
                        } else if (typeof showToast === 'function') {
                            showToast(data.error || 'Could not save device.', 'error');
                        }
                    })
                    .catch(function () {
                        btnSave.disabled = false;
                        if (typeof showToast === 'function') {
                            showToast('Network error while saving the device.', 'error');
                        }
                    });
            });
        }
    });
})();
