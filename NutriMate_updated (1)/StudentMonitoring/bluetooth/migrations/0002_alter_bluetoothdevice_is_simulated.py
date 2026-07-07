from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('bluetooth', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='bluetoothdevice',
            name='is_simulated',
            field=models.BooleanField(default=False),
        ),
    ]
