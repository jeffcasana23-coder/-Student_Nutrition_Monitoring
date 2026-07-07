from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Seed NutriMate with demo counselor/admin accounts and reference data.'

    def handle(self, *args, **options):
        from django.contrib.auth import get_user_model

        from students.models import Administrator, GuidanceCounselor
        from ai_services.models import MLModel
        from nutrition.models import Food
        from notifications.models import ReminderPreference

        User = get_user_model()

        def upsert_user(username, email, password, role, first_name, last_name):
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'role': role,
                    'first_name': first_name,
                    'last_name': last_name,
                },
            )
            if created:
                user.set_password(password)
                user.save()
            return user, created

        counselor, c_new = upsert_user(
            'counselor1', 'counselor1@nutrimate.local', 'counselor123',
            'counselor', 'Maria', 'Santos',
        )
        admin, a_new = upsert_user(
            'admin1', 'admin1@nutrimate.local', 'admin123',
            'admin', 'Admin', 'User',
        )

        GuidanceCounselor.objects.get_or_create(user=counselor)
        Administrator.objects.get_or_create(user=admin)

        foods = [
            ('Oatmeal', 'grains', 150, 5, 27, 3),
            ('Grilled Chicken', 'protein', 250, 30, 0, 12),
            ('Mixed Vegetables', 'vegetables', 80, 3, 12, 1),
            ('Banana', 'fruits', 105, 1, 27, 0),
            ('Brown Rice', 'grains', 215, 5, 45, 2),
            ('Egg', 'protein', 78, 6, 1, 5),
            ('Milk', 'dairy', 120, 8, 12, 5),
            ('Bread', 'grains', 80, 3, 15, 1),
        ]
        for name, group, cal, protein, carbs, fat in foods:
            Food.objects.get_or_create(
                name=name,
                defaults={
                    'food_group': group,
                    'calories_per_serving': cal,
                    'protein_g': protein,
                    'carbs_g': carbs,
                    'fat_g': fat,
                },
            )

        MLModel.objects.get_or_create(
            name='NutriMate Food Detector',
            model_type=MLModel.TYPE_FOOD,
            defaults={
                'version': 'simulation_v1',
                'description': 'Rule-based food recognition with color analysis',
                'is_active': True,
                'accuracy': 85.0,
            },
        )

        ReminderPreference.objects.get_or_create(user=counselor)
        ReminderPreference.objects.get_or_create(user=admin)

        created = sum([c_new, a_new])
        self.stdout.write(self.style.SUCCESS(
            f'Seed complete. {created} new demo account(s) created (counselor1, admin1). '
            f'Students register through the sign-up page.'
        ))
