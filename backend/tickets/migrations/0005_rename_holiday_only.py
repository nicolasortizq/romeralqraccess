from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tickets", "0004_onlineticket_valid_on_blackout_dates"),
    ]

    operations = [
        migrations.RenameField(
            model_name="onlineticket",
            old_name="valid_on_blackout_dates",
            new_name="holiday_only",
        ),
        migrations.AlterField(
            model_name="onlineticket",
            name="holiday_only",
            field=models.BooleanField(
                default=False,
                help_text="Sold as the holiday product (Jan 1): redeemable only on the season's blackout dates.",
            ),
        ),
    ]
