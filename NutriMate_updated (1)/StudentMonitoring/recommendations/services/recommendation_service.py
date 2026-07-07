from dataclasses import dataclass
from decimal import Decimal

from django.utils import timezone

from nutrition.services.summary_service import get_daily_summary
from recommendations.models import Recommendation


@dataclass
class RecommendationPlan:
    calorie_target: int
    protein_target_g: float
    water_target_ml: int
    exercise_minutes: int
    meal_plan: dict
    advice_items: list
    input_features: dict


class RecommendationService:
    """
    Rule-based recommendation engine. Replace ``generate()`` with an ML model later
    while keeping the same return type and Recommendation persistence.
    """

    PROTEIN_PER_KG = {
        'sedentary': 0.8,
        'light': 1.0,
        'moderate': 1.2,
        'active': 1.4,
        'extra': 1.6,
    }

    MEAL_SPLIT = {
        'breakfast': 0.25,
        'lunch': 0.35,
        'dinner': 0.30,
        'snacks': 0.10,
    }

    MEAL_TEMPLATES = {
        'breakfast': [
            ('Oatmeal with berries and nuts', 'grains'),
            ('Greek yogurt', 'dairy'),
            ('Boiled egg', 'protein'),
        ],
        'lunch': [
            ('Grilled chicken salad', 'protein'),
            ('Brown rice', 'grains'),
            ('Steamed vegetables', 'vegetables'),
        ],
        'dinner': [
            ('Baked fish or tofu', 'protein'),
            ('Quinoa', 'grains'),
            ('Mixed vegetable stir-fry', 'vegetables'),
        ],
        'snacks': [
            ('Fresh fruit', 'fruits'),
            ('Handful of nuts', 'fats'),
        ],
    }

    VEGETARIAN_SWAPS = {
        'Grilled chicken salad': 'Chickpea and vegetable salad',
        'Boiled egg': 'Tofu scramble',
        'Baked fish or tofu': 'Lentil curry with tofu',
    }

    @classmethod
    def _gather_inputs(cls, student):
        today = timezone.localdate()
        daily_record, _ = get_daily_summary(student, today)
        latest_health = student.health_records.first()

        return {
            'age': student.age or 20,
            'gender': student.gender,
            'height_cm': float(student.height_cm),
            'weight_kg': float(student.weight_kg),
            'bmi': float(student.bmi or 0),
            'bmi_category': student.bmi_category,
            'activity_level': student.activity_level,
            'health_conditions': student.health_conditions,
            'allergies': student.allergies,
            'dietary_preferences': student.dietary_preferences,
            'calories_today': daily_record.total_calories,
            'protein_today_g': float(daily_record.protein_g),
            'water_today_ml': daily_record.water_ml,
            'calorie_goal': student.daily_calorie_goal,
            'steps_today': latest_health.steps if latest_health else None,
            'heart_rate': latest_health.heart_rate if latest_health else None,
            'sleep_hours': float(latest_health.sleep_hours) if latest_health and latest_health.sleep_hours else None,
            'health_source': latest_health.source if latest_health else None,
        }

    @classmethod
    def _protein_target(cls, student, features):
        multiplier = cls.PROTEIN_PER_KG.get(features['activity_level'], 1.2)
        return round(features['weight_kg'] * multiplier, 1)

    @classmethod
    def _water_target(cls, student, features):
        if student.daily_water_goal_ml:
            return student.daily_water_goal_ml
        return int(features['weight_kg'] * 35)

    @classmethod
    def _exercise_minutes(cls, features):
        bmi_cat = features['bmi_category']
        activity = features['activity_level']
        steps = features.get('steps_today')
        heart_rate = features.get('heart_rate')

        base = 20
        if bmi_cat in ('Overweight', 'Obese'):
            base = 45
        elif activity in ('sedentary', 'light'):
            base = 30

        if steps is not None:
            if steps < 3000:
                base = max(base, 40)
            elif steps < 6000:
                base = max(base, 30)
            elif steps >= 10000:
                base = max(15, base - 10)

        if heart_rate and heart_rate > 100:
            base = max(15, base - 5)

        return base

    @classmethod
    def _calorie_target(cls, student, features):
        target = features['calorie_goal']
        if features['bmi_category'] == 'Underweight':
            target = int(target * 1.1)
        elif features['bmi_category'] in ('Overweight', 'Obese'):
            target = int(target * 0.9)
        return target

    @classmethod
    def _build_meal_plan(cls, calorie_target, dietary_preferences):
        is_vegetarian = 'vegetarian' in (dietary_preferences or '').lower()
        plan = {}

        for meal_key, ratio in cls.MEAL_SPLIT.items():
            meal_calories = int(calorie_target * ratio)
            template_key = 'snacks' if meal_key == 'snacks' else meal_key
            items = []
            for item_name, group in cls.MEAL_TEMPLATES.get(template_key, []):
                if is_vegetarian and item_name in cls.VEGETARIAN_SWAPS:
                    item_name = cls.VEGETARIAN_SWAPS[item_name]
                items.append({'name': item_name, 'group': group})

            plan[meal_key] = {
                'calories': meal_calories,
                'items': items,
            }

        return plan

    @classmethod
    def _build_advice(cls, student, features, protein_target, water_target, exercise_minutes):
        advice = []

        if features['protein_today_g'] < protein_target * 0.5:
            advice.append({
                'title': 'Increase protein intake',
                'description': (
                    f'You have consumed {features["protein_today_g"]:.0f}g protein today. '
                    f'Aim for {protein_target:.0f}g based on your weight and activity level.'
                ),
                'category': Recommendation.CATEGORY_HABIT,
                'priority': Recommendation.PRIORITY_HIGH,
            })
        else:
            advice.append({
                'title': 'Maintain balanced protein intake',
                'description': f'Keep protein around {protein_target:.0f}g per day to support healthy growth.',
                'category': Recommendation.CATEGORY_HABIT,
                'priority': Recommendation.PRIORITY_MEDIUM,
            })

        if features['calories_today'] < features['calorie_goal'] * 0.6:
            advice.append({
                'title': 'Add nutrient-dense meals',
                'description': 'Your calorie intake is below target. Include whole grains, lean protein, and healthy fats.',
                'category': Recommendation.CATEGORY_CALORIES,
                'priority': Recommendation.PRIORITY_HIGH,
            })

        advice.append({
            'title': 'Add more vegetables to meals',
            'description': 'Include at least 2 servings of vegetables at lunch and dinner for fiber and micronutrients.',
            'category': Recommendation.CATEGORY_HABIT,
            'priority': Recommendation.PRIORITY_MEDIUM,
        })

        if features['bmi_category'] in ('Overweight', 'Obese'):
            advice.append({
                'title': 'Reduce added sugar consumption',
                'description': 'Limit sugary drinks and snacks. Choose water and whole fruits instead.',
                'category': Recommendation.CATEGORY_HABIT,
                'priority': Recommendation.PRIORITY_HIGH,
            })
        else:
            advice.append({
                'title': 'Reduce sugar consumption',
                'description': 'Keep added sugars below 10% of daily calories for sustained energy.',
                'category': Recommendation.CATEGORY_HABIT,
                'priority': Recommendation.PRIORITY_LOW,
            })

        advice.append({
            'title': 'Stay hydrated throughout the day',
            'description': f'Drink at least {water_target} ml of water daily. You are at {features["water_today_ml"]} ml today.',
            'category': Recommendation.CATEGORY_WATER,
            'priority': Recommendation.PRIORITY_ONGOING,
        })

        advice.append({
            'title': f'Exercise {exercise_minutes} minutes daily',
            'description': 'Include brisk walking, cycling, or school sports to support cardiovascular health.',
            'category': Recommendation.CATEGORY_EXERCISE,
            'priority': Recommendation.PRIORITY_MEDIUM,
        })

        if features.get('steps_today') is not None:
            steps = features['steps_today']
            source = features.get('health_source', 'device')
            advice.append({
                'title': 'Activity from your health device',
                'description': (
                    f'Your device recorded {steps:,} steps'
                    f'{" and heart rate " + str(features["heart_rate"]) + " bpm" if features.get("heart_rate") else ""}. '
                    f'Recommendations factor in this {source} data.'
                ),
                'category': Recommendation.CATEGORY_EXERCISE,
                'priority': Recommendation.PRIORITY_MEDIUM,
            })

        if student.allergies:
            advice.append({
                'title': 'Allergy-aware meal choices',
                'description': f'Avoid foods containing: {student.allergies}. Check labels and school cafeteria options.',
                'category': Recommendation.CATEGORY_GENERAL,
                'priority': Recommendation.PRIORITY_HIGH,
            })

        if student.health_conditions:
            advice.append({
                'title': 'Health condition considerations',
                'description': f'Follow guidance for: {student.health_conditions}. Consult your counselor for personalized plans.',
                'category': Recommendation.CATEGORY_GENERAL,
                'priority': Recommendation.PRIORITY_HIGH,
            })

        return advice

    @classmethod
    def build_plan(cls, student) -> RecommendationPlan:
        features = cls._gather_inputs(student)
        calorie_target = cls._calorie_target(student, features)
        protein_target = cls._protein_target(student, features)
        water_target = cls._water_target(student, features)
        exercise_minutes = cls._exercise_minutes(features)
        meal_plan = cls._build_meal_plan(calorie_target, features['dietary_preferences'])
        advice_items = cls._build_advice(
            student, features, protein_target, water_target, exercise_minutes,
        )

        return RecommendationPlan(
            calorie_target=calorie_target,
            protein_target_g=protein_target,
            water_target_ml=water_target,
            exercise_minutes=exercise_minutes,
            meal_plan=meal_plan,
            advice_items=advice_items,
            input_features=features,
        )

    @classmethod
    def generate(cls, student):
        """Generate and persist a new recommendation set for the student."""
        plan = cls.build_plan(student)

        Recommendation.objects.filter(student=student, is_active=True).update(is_active=False)

        master = Recommendation.objects.create(
            student=student,
            title='Personalized Nutrition Plan',
            description='Daily targets and meal plan based on your profile and recent intake.',
            category=Recommendation.CATEGORY_GENERAL,
            priority=Recommendation.PRIORITY_ONGOING,
            meal_plan=plan.meal_plan,
            calorie_target=plan.calorie_target,
            protein_target_g=Decimal(str(plan.protein_target_g)),
            water_target_ml=plan.water_target_ml,
            exercise_minutes=plan.exercise_minutes,
            input_features=plan.input_features,
            source=Recommendation.SOURCE_RULE,
            is_active=True,
        )

        advice_records = []
        for item in plan.advice_items:
            advice_records.append(Recommendation.objects.create(
                student=student,
                title=item['title'],
                description=item['description'],
                category=item['category'],
                priority=item['priority'],
                input_features=plan.input_features,
                source=Recommendation.SOURCE_RULE,
                is_active=True,
            ))

        return master, advice_records

    @classmethod
    def get_active_plan(cls, student):
        """Return master plan and active advice items for display."""
        master = (
            Recommendation.objects.filter(
                student=student, is_active=True, category=Recommendation.CATEGORY_GENERAL,
            )
            .exclude(meal_plan={})
            .first()
        )
        if not master:
            master = Recommendation.objects.filter(
                student=student, is_active=True,
            ).exclude(category=Recommendation.CATEGORY_GENERAL).first()

        advice = Recommendation.objects.filter(
            student=student, is_active=True,
        ).exclude(category=Recommendation.CATEGORY_GENERAL)

        if not master and not advice.exists():
            return None, []

        if not master:
            master = Recommendation.objects.filter(student=student, is_active=True).first()

        return master, list(advice)
