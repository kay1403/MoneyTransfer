from django.db import models
from accounts.models import User

class Transaction(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('CONFIRMED', 'Confirmed'),
        ('PAID', 'Paid'),
        ('FAILED', 'Failed'),
    )
    
    MOMO_STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('SUCCESSFUL', 'Successful'),
        ('FAILED', 'Failed'),
    )

    sender = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='transactions_sent'
    )
    receiver = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='transactions_received'
    )

    # Montants
    amount_sender = models.DecimalField(max_digits=12, decimal_places=2)
    amount_receiver = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency_sender = models.CharField(max_length=5)
    currency_receiver = models.CharField(max_length=5)
    
    # Frais (NOUVEAU)
    fee_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=12.00)  # 12% par défaut
    fee_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    amount_after_fees = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    
    conversion_rate = models.DecimalField(max_digits=12, decimal_places=6, null=True, blank=True)
    
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    
    proof = models.ImageField(upload_to='proofs/', null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    
    # MoMo fields
    momo_reference_id = models.UUIDField(unique=True, null=True, blank=True)
    momo_status = models.CharField(max_length=10, choices=MOMO_STATUS_CHOICES, null=True, blank=True)
    momo_external_id = models.CharField(max_length=100, null=True, blank=True)
    momo_payee_note = models.TextField(blank=True)
    payment_retry_count = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.sender.username} → {self.receiver.username} : {self.amount_receiver} {self.currency_receiver} ({self.status})"
    
    def calculate_fees(self):
        """Calcule les frais basés sur le pourcentage"""
        if self.amount_sender and self.fee_percentage:
            self.fee_amount = (self.amount_sender * self.fee_percentage) / 100
            self.amount_after_fees = self.amount_sender - self.fee_amount
            return self.amount_after_fees
        return self.amount_sender


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    transaction = models.ForeignKey(Transaction, on_delete=models.CASCADE, null=True, blank=True)
    message = models.TextField()
    read_status = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Notification pour {self.user.username}: {self.message[:50]}"


class FeeConfiguration(models.Model):
    """Configuration globale des frais (modifiable par admin)"""
    fee_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=12.00)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    comment = models.TextField(blank=True)
    
    def __str__(self):
        return f"Frais: {self.fee_percentage}% (mis à jour le {self.updated_at})"
    
    class Meta:
        verbose_name = "Configuration des frais"
        verbose_name_plural = "Configurations des frais"
