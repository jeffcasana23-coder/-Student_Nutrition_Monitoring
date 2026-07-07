import base64
import hashlib
import io
import json
import math

from cryptography.fernet import Fernet
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from PIL import Image

from accounts.models import FaceEncoding


def _get_fernet():
    key = getattr(settings, 'FACE_ENCRYPTION_KEY', None)
    if not key:
        key = hashlib.sha256(settings.SECRET_KEY.encode()).digest()
        key = base64.urlsafe_b64encode(key)
    elif isinstance(key, str):
        key = key.encode()
    return Fernet(key)


def _decode_image(image_b64):
    if ',' in image_b64:
        image_b64 = image_b64.split(',', 1)[1]
    return base64.b64decode(image_b64)


def _image_to_embedding(image_bytes):
    """Lightweight 256-dim embedding from grayscale pixels (works without dlib)."""
    img = Image.open(io.BytesIO(image_bytes)).convert('L').resize((16, 16))
    pixels = [p / 255.0 for p in img.getdata()]
    norm = math.sqrt(sum(p * p for p in pixels)) or 1.0
    return [p / norm for p in pixels]


def _try_face_recognition_embedding(image_bytes):
    try:
        import face_recognition
        import numpy as np

        arr = face_recognition.load_image_file(io.BytesIO(image_bytes))
        encodings = face_recognition.face_encodings(arr)
        if encodings:
            return encodings[0].tolist()
    except Exception:
        pass
    return None


def compute_embedding(image_b64):
    image_bytes = _decode_image(image_b64)
    embedding = _try_face_recognition_embedding(image_bytes)
    if embedding is None:
        embedding = _image_to_embedding(image_bytes)
    return embedding, image_bytes


def encrypt_embedding(embedding):
    payload = json.dumps(embedding).encode()
    return _get_fernet().encrypt(payload).decode()


def decrypt_embedding(encrypted_template):
    payload = _get_fernet().decrypt(encrypted_template.encode())
    return json.loads(payload.decode())


def _cosine_similarity(a, b):
    if len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


def register_faces(user, images_b64):
    """Store encrypted embeddings from multiple captures."""
    stored = []
    with transaction.atomic():
        user.face_encodings.filter(is_active=True).update(is_active=False)
        for index, image_b64 in enumerate(images_b64[:5]):
            embedding, _ = compute_embedding(image_b64)
            encrypted = encrypt_embedding(embedding)
            template_hash = hashlib.sha256(json.dumps(embedding).encode()).hexdigest()
            enc, _ = FaceEncoding.objects.update_or_create(
                user=user,
                capture_index=index,
                defaults={
                    'encrypted_template': encrypted,
                    'template_hash': template_hash,
                    'is_active': True,
                    'last_used': None,
                },
            )
            stored.append(enc)
        user.face_login_enabled = bool(stored)
        user.save(update_fields=['face_login_enabled'])
    return stored


def verify_face(user, image_b64):
    embedding, _ = compute_embedding(image_b64)
    threshold = getattr(settings, 'FACE_MATCH_THRESHOLD', 0.85)
    encodings = user.face_encodings.filter(is_active=True)

    best = 0.0
    for enc in encodings:
        stored = decrypt_embedding(enc.encrypted_template)
        score = _cosine_similarity(embedding, stored)
        best = max(best, score)

    if best >= threshold:
        encodings.update(last_used=timezone.now())
        return True, best
    return False, best
