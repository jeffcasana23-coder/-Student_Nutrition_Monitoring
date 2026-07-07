from decimal import Decimal

from django.core.exceptions import ValidationError
from PIL import Image, ImageFilter, ImageStat

from nutrition.models import Food

ALLOWED_TYPES = {'JPEG', 'PNG', 'WEBP'}
MAX_SIZE_MB = 5

FOOD_CATALOG = [
    {'name': 'rice', 'keywords': ['white', 'grain'], 'calories': 200, 'group': 'grains', 'protein': 4, 'carbs': 45, 'fat': 1},
    {'name': 'chicken', 'keywords': ['brown', 'meat'], 'calories': 250, 'group': 'protein', 'protein': 30, 'carbs': 0, 'fat': 12},
    {'name': 'fish', 'keywords': ['gray', 'protein'], 'calories': 180, 'group': 'protein', 'protein': 25, 'carbs': 0, 'fat': 8},
    {'name': 'egg', 'keywords': ['yellow', 'white'], 'calories': 90, 'group': 'protein', 'protein': 6, 'carbs': 1, 'fat': 6},
    {'name': 'bread', 'keywords': ['tan', 'brown'], 'calories': 120, 'group': 'grains', 'protein': 4, 'carbs': 22, 'fat': 2},
    {'name': 'vegetables', 'keywords': ['green'], 'calories': 80, 'group': 'vegetables', 'protein': 3, 'carbs': 12, 'fat': 1},
    {'name': 'fruits', 'keywords': ['red', 'orange'], 'calories': 105, 'group': 'fruits', 'protein': 1, 'carbs': 27, 'fat': 0},
    {'name': 'milk', 'keywords': ['white', 'liquid'], 'calories': 150, 'group': 'dairy', 'protein': 8, 'carbs': 12, 'fat': 8},
]

COLOR_PROFILES = {
    'oatmeal': {'tan': 0.45, 'white': 0.35, 'brown': 0.2},
    'grilled chicken': {'brown': 0.45, 'red': 0.2, 'orange': 0.15, 'tan': 0.15, 'yellow': 0.05},
    'chicken': {'brown': 0.45, 'red': 0.2, 'orange': 0.15, 'tan': 0.15, 'yellow': 0.05},
    'mixed vegetables': {'green': 0.65, 'orange': 0.18, 'yellow': 0.1, 'red': 0.07},
    'vegetables': {'green': 0.65, 'orange': 0.15, 'yellow': 0.1, 'red': 0.1},
    'banana': {'yellow': 0.75, 'tan': 0.15, 'white': 0.1},
    'brown rice': {'tan': 0.55, 'brown': 0.35, 'white': 0.1},
    'rice': {'white': 0.65, 'tan': 0.25, 'brown': 0.1},
    'egg': {'white': 0.55, 'yellow': 0.35, 'tan': 0.1},
    'milk': {'white': 0.8, 'gray': 0.2},
    'bread': {'tan': 0.55, 'brown': 0.35, 'yellow': 0.1},
    'fish': {'white': 0.35, 'gray': 0.35, 'brown': 0.2, 'tan': 0.1},
}

TEXTURE_PROFILES = {
    'oatmeal': {'ideal': 0.18, 'weight': 0.22, 'smooth': True},
    'rice': {'ideal': 0.2, 'weight': 0.14, 'smooth': True},
    'brown rice': {'ideal': 0.22, 'weight': 0.14, 'smooth': True},
    'bread': {'ideal': 0.28, 'weight': 0.12, 'smooth': False},
    'grilled chicken': {'ideal': 0.5, 'weight': 0.26, 'smooth': False},
    'chicken': {'ideal': 0.5, 'weight': 0.26, 'smooth': False},
    'fish': {'ideal': 0.46, 'weight': 0.24, 'smooth': False},
    'egg': {'ideal': 0.22, 'weight': 0.14, 'smooth': True},
    'mixed vegetables': {'ideal': 0.44, 'weight': 0.2, 'smooth': False},
    'vegetables': {'ideal': 0.42, 'weight': 0.18, 'smooth': False},
}

GROUP_PROFILES = {
    'fruits': {'yellow': 0.35, 'red': 0.3, 'orange': 0.2, 'green': 0.15},
    'vegetables': {'green': 0.6, 'orange': 0.2, 'yellow': 0.1, 'red': 0.1},
    'grains': {'tan': 0.45, 'brown': 0.3, 'white': 0.25},
    'protein': {'brown': 0.35, 'tan': 0.25, 'white': 0.2, 'yellow': 0.1, 'gray': 0.1},
    'dairy': {'white': 0.75, 'yellow': 0.15, 'gray': 0.1},
    'fats': {'yellow': 0.45, 'white': 0.25, 'tan': 0.2, 'brown': 0.1},
}

FILENAME_HINTS = {
    'chicken': ['chicken', 'manok', 'poultry'],
    'fish': ['fish', 'tilapia', 'salmon', 'tuna', 'bangus'],
    'egg': ['egg', 'itlog'],
    'rice': ['rice', 'kanin'],
    'oatmeal': ['oat', 'oatmeal'],
    'banana': ['banana', 'saging'],
    'vegetables': ['vegetable', 'veggie', 'gulay'],
    'bread': ['bread', 'toast'],
    'milk': ['milk', 'gatas'],
}


def validate_image(uploaded_file):
    if uploaded_file.size > MAX_SIZE_MB * 1024 * 1024:
        raise ValidationError(f'Image must be under {MAX_SIZE_MB} MB.')

    try:
        img = Image.open(uploaded_file)
        img.verify()
    except Exception as exc:
        raise ValidationError('Invalid image file.') from exc

    uploaded_file.seek(0)
    img = Image.open(uploaded_file)
    if img.format not in ALLOWED_TYPES:
        raise ValidationError('Only JPEG, PNG, and WEBP images are allowed.')
    uploaded_file.seek(0)
    return img


def _classify_pixel(r, g, b):
    if r > 215 and g > 215 and b > 205:
        return 'white'
    if r < 85 and g < 85 and b < 85:
        return 'gray'
    if g > r + 20 and g > b + 15:
        return 'green'
    if r > 145 and g < 115 and b < 115:
        return 'red'
    if r > 185 and 95 < g < 175 and b < 95:
        return 'orange'
    if r > 175 and g > 145 and b < 110:
        return 'yellow'
    if r > 105 and g > 70 and b < 95 and r > g + 20:
        return 'brown'
    if r > 120 and g > 100 and b > 70:
        return 'tan'
    return 'mixed'


def _image_features(img):
    small = img.convert('RGB').resize((96, 96))
    pixels = list(small.getdata())
    counts = {name: 0 for name in [
        'white', 'gray', 'green', 'red', 'orange', 'yellow', 'brown', 'tan', 'mixed',
    ]}
    saturation_total = 0

    for r, g, b in pixels:
        counts[_classify_pixel(r, g, b)] += 1
        channel_max = max(r, g, b)
        channel_min = min(r, g, b)
        saturation_total += 0 if channel_max == 0 else (channel_max - channel_min) / channel_max

    total = len(pixels) or 1
    color_profile = {name: count / total for name, count in counts.items()}

    gray = small.convert('L')
    edges = gray.filter(ImageFilter.FIND_EDGES)
    edge_mean = ImageStat.Stat(edges).mean[0] / 255
    contrast = ImageStat.Stat(gray).stddev[0] / 128

    return {
        'colors': color_profile,
        'texture': min(1, (edge_mean * 1.8) + (contrast * 0.35)),
        'saturation': saturation_total / total,
    }


def _food_candidates():
    foods = list(Food.objects.filter(is_active=True))
    candidates = []
    if foods:
        candidates = [
            {
                'name': food.name,
                'group': food.food_group,
                'calories': food.calories_per_serving,
                'protein': food.protein_g,
                'carbs': food.carbs_g,
                'fat': food.fat_g,
            }
            for food in foods
        ]

    existing_names = {food['name'].lower() for food in candidates}
    for food in FOOD_CATALOG:
        if food['name'].lower() not in existing_names:
            candidates.append(food)
    return candidates


def _profile_for_food(food):
    name = food['name'].lower()
    for key, profile in COLOR_PROFILES.items():
        if key in name:
            return profile
    return GROUP_PROFILES.get(food['group'], {})


def _texture_profile_for_food(food):
    name = food['name'].lower()
    for key, profile in TEXTURE_PROFILES.items():
        if key in name:
            return profile
    if food['group'] == 'protein':
        return {'ideal': 0.46, 'weight': 0.2, 'smooth': False}
    if food['group'] in {'grains', 'dairy'}:
        return {'ideal': 0.22, 'weight': 0.12, 'smooth': True}
    return {'ideal': 0.34, 'weight': 0.1, 'smooth': False}


def _filename_boost(food, filename):
    if not filename:
        return 0
    normalized = filename.lower()
    name = food['name'].lower()
    if name in normalized:
        return 0.45
    for key, hints in FILENAME_HINTS.items():
        if key in name and any(hint in normalized for hint in hints):
            return 0.38
    return 0


def _filename_conflict_penalty(food, filename):
    if not filename:
        return 0
    normalized = filename.lower()
    name = food['name'].lower()
    hinted_keys = [
        key for key, hints in FILENAME_HINTS.items()
        if any(hint in normalized for hint in hints)
    ]
    if not hinted_keys:
        return 0
    if any(key in name for key in hinted_keys):
        return 0
    return 0.18


def _score_food(food, features, filename=''):
    image_profile = features['colors']
    expected = _profile_for_food(food)
    if not expected:
        return 0.25

    match = sum(image_profile.get(color, 0) * weight for color, weight in expected.items())
    expected_coverage = sum(image_profile.get(color, 0) for color in expected)
    texture_profile = _texture_profile_for_food(food)
    texture_distance = abs(features['texture'] - texture_profile['ideal'])
    texture_score = max(0, texture_profile['weight'] * (1 - (texture_distance * 2.2)))
    background_penalty = image_profile.get('mixed', 0) * 0.1

    name = food['name'].lower()
    protein_signal = image_profile.get('brown', 0) + image_profile.get('yellow', 0) + image_profile.get('gray', 0)
    grain_signal = image_profile.get('tan', 0) + image_profile.get('white', 0)
    protein_boost = 0
    grain_penalty = 0

    if food['group'] == 'protein' or any(token in name for token in ['chicken', 'fish']):
        protein_boost = min(0.2, (features['texture'] * 0.15) + (protein_signal * 0.12))
    if any(token in name for token in ['oatmeal', 'rice', 'bread']):
        if features['texture'] > 0.32:
            grain_penalty += min(0.24, (features['texture'] - 0.32) * 0.7)
        if protein_signal > grain_signal:
            grain_penalty += 0.12
    if 'oatmeal' in name and image_profile.get('brown', 0) > image_profile.get('white', 0):
        grain_penalty += 0.1
    if food['group'] == 'vegetables' and image_profile.get('green', 0) < 0.18:
        grain_penalty += 0.28
    if food['group'] == 'fruits' and image_profile.get('yellow', 0) + image_profile.get('red', 0) < 0.18:
        grain_penalty += 0.18

    score = (
        0.2
        + match
        + (expected_coverage * 0.32)
        + texture_score
        + protein_boost
        + _filename_boost(food, filename)
        - background_penalty
        - grain_penalty
        - _filename_conflict_penalty(food, filename)
    )
    return max(0.05, min(1.25, score))


def _match_foods(features, filename=''):
    scored = []
    for food in _food_candidates():
        score = _score_food(food, features, filename)
        scored.append((food, score))

    scored.sort(key=lambda item: item[1], reverse=True)
    best_score = scored[0][1] if scored else 0
    second_score = scored[1][1] if len(scored) > 1 else 0
    separation = max(0, best_score - second_score)

    matched = []
    for rank, (food, score) in enumerate(scored[:5]):
        confidence = max(0.3, min(0.92, score + (separation * 0.45) - (rank * 0.05)))
        matched.append({
            'name': food['name'],
            'confidence': round(confidence, 2),
            'confidence_pct': round(confidence * 100),
            'calories': int(food['calories'] or 0),
            'food_group': food['group'],
            'protein_g': float(Decimal(food['protein'] or 0)),
            'carbs_g': float(Decimal(food['carbs'] or 0)),
            'fat_g': float(Decimal(food['fat'] or 0)),
        })

    return matched


def detect_foods(uploaded_file):
    img = validate_image(uploaded_file)

    features = _image_features(img)
    items = _match_foods(features, getattr(uploaded_file, 'name', ''))
    avg_confidence = sum(i['confidence'] for i in items) / len(items)
    return items, round(avg_confidence, 2), 'visual_profile_v3'
