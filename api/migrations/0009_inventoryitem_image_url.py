from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('api', '0008_garagefile'),
    ]
    operations = [
        migrations.AddField(
            model_name='inventoryitem',
            name='image_url',
            field=models.CharField(blank=True, default='', max_length=500),
        ),
    ]
