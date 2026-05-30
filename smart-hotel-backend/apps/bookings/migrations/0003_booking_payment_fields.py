from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('bookings', '0002_bookingroom_subtotal_bookingstatushistory'),
    ]

    operations = [
        migrations.AddField(
            model_name='booking',
            name='paid_amount',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=14),
        ),
        migrations.AddField(
            model_name='booking',
            name='payment_status',
            field=models.CharField(
                choices=[('unpaid', 'Unpaid'), ('partial', 'Partial'), ('paid', 'Paid')],
                default='unpaid',
                max_length=20,
            ),
        ),
    ]
