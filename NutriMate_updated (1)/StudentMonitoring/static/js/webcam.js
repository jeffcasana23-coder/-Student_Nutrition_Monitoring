// Webcam capture helper for face login/register
async function startWebcam(videoEl) {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error('WEBCAM_UNSUPPORTED');
    }
    const stream = await navigator.mediaDevices.getUserMedia({
        video: {
            facingMode: 'user',
            width: { ideal: 640 },
            height: { ideal: 480 },
        },
        audio: false,
    });
    videoEl.srcObject = stream;
    await videoEl.play();
    return stream;
}

function captureFrame(videoEl) {
    const canvas = document.createElement('canvas');
    canvas.width = videoEl.videoWidth || 320;
    canvas.height = videoEl.videoHeight || 240;
    canvas.getContext('2d').drawImage(videoEl, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL('image/jpeg', 0.85);
}

function stopWebcam(stream) {
    if (stream) {
        stream.getTracks().forEach(function(track) { track.stop(); });
    }
}

function appendCapture(form, dataUrl, inputName, replaceExisting) {
    if (replaceExisting) {
        form.querySelectorAll('input[name="' + (inputName || 'captures') + '"]').forEach(function(input) {
            input.remove();
        });
    }
    const input = document.createElement('input');
    input.type = 'hidden';
    input.name = inputName || 'captures';
    input.value = dataUrl;
    form.appendChild(input);
}

function getWebcamErrorMessage(error) {
    if (!error) return 'Webcam access is required for face login.';
    if (error.message === 'WEBCAM_UNSUPPORTED') return 'This browser does not support camera login.';
    if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
        return 'Camera permission is required for face login.';
    }
    if (error.name === 'NotFoundError' || error.name === 'DevicesNotFoundError') {
        return 'No camera was found on this device.';
    }
    return 'Webcam access is required for face login.';
}
