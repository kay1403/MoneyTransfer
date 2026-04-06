from django.db.models.signals import post_migrate
from django.dispatch import receiver
from .models import FeeConfiguration

@receiver(post_migrate)
def create_default_fee_config(sender, **kwargs):
    if sender.name == 'transactions':
        if not FeeConfiguration.objects.exists():
            FeeConfiguration.objects.create(
                fee_percentage=12.00,
                comment="Configuration initiale: 12% de frais"
            )
            print("✅ Configuration des frais par défaut créée (12%)")
