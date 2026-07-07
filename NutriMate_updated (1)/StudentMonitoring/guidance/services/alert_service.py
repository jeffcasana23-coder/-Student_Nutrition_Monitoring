from django.utils import timezone

from guidance.models import HealthAlert


class AlertService:
    """Evaluate student health data and create or update health alerts."""

    @staticmethod
    def _severity_for_bmi(category):
        if category == 'Obese':
            return HealthAlert.SEVERITY_CRITICAL
        if category == 'Overweight':
            return HealthAlert.SEVERITY_HIGH
        if category == 'Underweight':
            return HealthAlert.SEVERITY_HIGH
        return HealthAlert.SEVERITY_LOW

    @staticmethod
    def _notify_counselor(student, message):
        from notifications.services.notification_service import NotificationService
        NotificationService.notify_counselor_health_alert(student, message)

    @classmethod
    def sync_student_alerts(cls, student):
        created = []

        if student.is_at_risk or student.bmi_category in ('Underweight', 'Overweight', 'Obese'):
            alert, was_created = HealthAlert.objects.get_or_create(
                student=student,
                alert_type='bmi_risk',
                is_resolved=False,
                defaults={
                    'severity': cls._severity_for_bmi(student.bmi_category),
                    'message': (
                        f'BMI is {student.bmi} ({student.bmi_category}). '
                        f'Nutritional intervention may be needed.'
                    ),
                },
            )
            if not was_created and alert.message != (
                f'BMI is {student.bmi} ({student.bmi_category}). '
                f'Nutritional intervention may be needed.'
            ):
                alert.message = (
                    f'BMI is {student.bmi} ({student.bmi_category}). '
                    f'Nutritional intervention may be needed.'
                )
                alert.severity = cls._severity_for_bmi(student.bmi_category)
                alert.save()
            if was_created:
                created.append(alert)
                cls._notify_counselor(student, alert.message)

        from nutrition.models import NutritionRecord
        today = timezone.localdate()
        record = NutritionRecord.objects.filter(student=student, date=today).first()
        if record and record.meal_count > 0 and record.total_calories < student.daily_calorie_goal * 0.4:
            alert, was_created = HealthAlert.objects.get_or_create(
                student=student,
                alert_type='low_calorie_intake',
                is_resolved=False,
                defaults={
                    'severity': HealthAlert.SEVERITY_MEDIUM,
                    'message': (
                        f'Low calorie intake today ({record.total_calories} kcal vs '
                        f'{student.daily_calorie_goal} kcal goal).'
                    ),
                },
            )
            if was_created:
                created.append(alert)
                cls._notify_counselor(student, alert.message)

        if student.allergies and not HealthAlert.objects.filter(
            student=student, alert_type='allergy_on_file', is_resolved=False,
        ).exists():
            alert = HealthAlert.objects.create(
                student=student,
                alert_type='allergy_on_file',
                severity=HealthAlert.SEVERITY_LOW,
                message=f'Food allergies on record: {student.allergies}',
            )
            created.append(alert)

        return created

    @classmethod
    def sync_all_assigned(cls, counselor):
        from students.models import Student
        alerts = []
        for student in Student.objects.filter(assigned_counselor=counselor):
            alerts.extend(cls.sync_student_alerts(student))
        return alerts
