from decimal import Decimal, ROUND_HALF_UP


ACTIVITY_MULTIPLIERS = {
    'sedentary': Decimal('1.2'),
    'light': Decimal('1.375'),
    'moderate': Decimal('1.55'),
    'active': Decimal('1.725'),
    'extra': Decimal('1.9'),
}


def calculate_bmi(weight_kg, height_cm):
    height_m = Decimal(height_cm) / Decimal('100')
    if height_m <= 0:
        return Decimal('0')
    bmi = Decimal(weight_kg) / (height_m * height_m)
    return bmi.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def get_bmi_category(bmi):
    bmi = Decimal(bmi)
    if bmi < Decimal('18.5'):
        return 'Underweight'
    if bmi < Decimal('25'):
        return 'Normal'
    if bmi < Decimal('30'):
        return 'Overweight'
    return 'Obese'


def calculate_ideal_weight(height_cm, gender='M'):
    """Devine formula (kg) using height in cm."""
    height_in = Decimal(height_cm) / Decimal('2.54')
    if gender == 'F':
        base = Decimal('45.5')
        per_inch = Decimal('2.3')
    else:
        base = Decimal('50')
        per_inch = Decimal('2.3')
    inches_over_5ft = max(height_in - Decimal('60'), Decimal('0'))
    return (base + per_inch * inches_over_5ft).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def calculate_daily_calories(weight_kg, height_cm, age, gender='M', activity_level='moderate'):
    """Mifflin-St Jeor BMR × activity multiplier."""
    weight = Decimal(weight_kg)
    height = Decimal(height_cm)
    age = Decimal(age or 20)

    if gender == 'F':
        bmr = Decimal('10') * weight + Decimal('6.25') * height - Decimal('5') * age - Decimal('161')
    else:
        bmr = Decimal('10') * weight + Decimal('6.25') * height - Decimal('5') * age + Decimal('5')

    multiplier = ACTIVITY_MULTIPLIERS.get(activity_level, Decimal('1.55'))
    calories = (bmr * multiplier).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    return max(int(calories), 1200)


def update_student_metrics(student, record_history=True):
    """Recalculate BMI, ideal weight, calories; optionally record history."""
    from students.models import BMIHistory, WeightHistory

    bmi = calculate_bmi(student.weight_kg, student.height_cm)
    category = get_bmi_category(bmi)
    age = student.age or 20

    student.bmi = bmi
    student.bmi_category = category
    student.ideal_weight_kg = calculate_ideal_weight(student.height_cm, student.gender)
    student.ideal_calories = calculate_daily_calories(
        student.weight_kg, student.height_cm, age, student.gender, student.activity_level,
    )
    student.daily_calorie_goal = student.ideal_calories
    student.is_at_risk = category in ('Underweight', 'Overweight', 'Obese')
    student.save()

    if record_history:
        BMIHistory.objects.create(
            student=student,
            weight_kg=student.weight_kg,
            height_cm=student.height_cm,
            bmi=bmi,
            bmi_category=category,
            source=BMIHistory.SOURCE_PROFILE,
        )
        WeightHistory.objects.create(
            student=student,
            weight_kg=student.weight_kg,
            source=WeightHistory.SOURCE_PROFILE,
        )

    return student
