from django.contrib import admin
from django.contrib import messages
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from .models import Transaction, Notification, FeeConfiguration

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('id', 'sender_link', 'receiver_link', 'amount_sender', 'fee_display', 
                    'amount_after_fees_display', 'amount_receiver', 'status', 'momo_status', 'created_at')
    list_filter = ('status', 'momo_status', 'currency_sender', 'currency_receiver')
    search_fields = ('sender__username', 'receiver__username', 'sender__email', 'receiver__email')
    readonly_fields = ('sender', 'receiver', 'amount_sender', 'currency_sender', 
                       'proof_preview', 'created_at', 'updated_at', 'momo_reference_id', 
                       'momo_status', 'momo_external_id', 'payment_retry_count',
                       'fee_percentage', 'fee_amount', 'amount_after_fees')
    
    fieldsets = (
        ('Informations Transaction', {
            'fields': ('sender', 'receiver', 'status')
        }),
        ('Montants envoyés (Lecture seule)', {
            'fields': ('amount_sender', 'currency_sender', 'proof_preview')
        }),
        ('💰 Frais de transaction', {
            'fields': ('fee_percentage', 'fee_amount', 'amount_after_fees'),
            'description': mark_safe('<strong>⚠️ Important:</strong> Les frais sont déduits du montant envoyé. '
                                    'Le montant après frais sera converti dans la devise du receiver.')
        }),
        ('Montant à recevoir (Admin seulement)', {
            'fields': ('amount_receiver', 'currency_receiver', 'conversion_rate'),
            'description': 'Le receiver recevra ce montant (déjà converti et après déduction des frais)'
        }),
        ('Paiement Mobile Money', {
            'fields': ('momo_status', 'momo_reference_id', 'momo_external_id', 'payment_retry_count'),
            'classes': ('collapse',)
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def sender_link(self, obj):
        url = reverse('admin:accounts_user_change', args=[obj.sender.id])
        return format_html('<a href="{}">{}</a>', url, obj.sender.username)
    sender_link.short_description = 'Expéditeur'
    
    def receiver_link(self, obj):
        url = reverse('admin:accounts_user_change', args=[obj.receiver.id])
        return format_html('<a href="{}">{}</a>', url, obj.receiver.username)
    receiver_link.short_description = 'Destinataire'
    
    def fee_display(self, obj):
        return f"{obj.fee_percentage}%"
    fee_display.short_description = 'Frais %'
    
    def amount_after_fees_display(self, obj):
        if obj.amount_after_fees:
            return f"{obj.amount_after_fees} {obj.currency_sender}"
        return "-"
    amount_after_fees_display.short_description = 'Après frais'
    
    def proof_preview(self, obj):
        if obj.proof:
            return format_html('<a href="{}" target="_blank">Voir la preuve</a>', obj.proof.url)
        return "Aucune preuve"
    proof_preview.short_description = 'Preuve'
    
    actions = ['confirm_transaction', 'retry_payment']
    
    def confirm_transaction(self, request, queryset):
        """Action admin pour confirmer et déclencher paiement MoMo"""
        for transaction in queryset.filter(status='PENDING'):
            transaction.status = 'CONFIRMED'
            transaction.save()
            
            from transactions.tasks import process_momo_payment
            process_momo_payment.delay(transaction.id)
            
            messages.success(request, f"Transaction #{transaction.id} confirmée. Paiement MoMo déclenché.")
    confirm_transaction.short_description = "Confirmer et payer les transactions sélectionnées"
    
    def retry_payment(self, request, queryset):
        """Réessayer le paiement MoMo"""
        for transaction in queryset.filter(momo_status='FAILED'):
            from transactions.tasks import process_momo_payment
            process_momo_payment.delay(transaction.id)
            messages.success(request, f"Re-tentative de paiement pour transaction #{transaction.id}")
    retry_payment.short_description = "Réessayer le paiement MoMo"
    
    def save_model(self, request, obj, form, change):
        """Si admin modifie amount_receiver, recalculer le taux"""
        if 'amount_receiver' in form.changed_data and obj.amount_receiver:
            if obj.amount_after_fees and obj.amount_receiver:
                obj.conversion_rate = obj.amount_receiver / obj.amount_after_fees
        super().save_model(request, obj, form, change)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'message_preview', 'read_status', 'created_at')
    list_filter = ('read_status', 'created_at')
    search_fields = ('user__username', 'message')
    readonly_fields = ('user', 'transaction', 'message', 'created_at')
    
    def message_preview(self, obj):
        return obj.message[:100] + '...' if len(obj.message) > 100 else obj.message
    message_preview.short_description = 'Message'
