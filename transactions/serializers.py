from rest_framework import serializers
from decimal import Decimal
from .models import Transaction, FeeConfiguration
from .utils import get_exchange_rate

class TransactionSerializer(serializers.ModelSerializer):
    fee_percentage_display = serializers.SerializerMethodField()
    estimated_receiver_amount = serializers.SerializerMethodField()
    
    class Meta:
        model = Transaction
        fields = '__all__'
        read_only_fields = ('status', 'amount_receiver', 'conversion_rate', 
                           'is_verified', 'created_at', 'updated_at',
                           'momo_reference_id', 'momo_status', 'momo_external_id',
                           'payment_retry_count', 'fee_amount', 'amount_after_fees')
    
    def get_fee_percentage_display(self, obj):
        return f"{obj.fee_percentage}%"
    
    def get_estimated_receiver_amount(self, obj):
        if obj.amount_sender and obj.conversion_rate:
            after_fees = obj.amount_sender - ((obj.amount_sender * obj.fee_percentage) / 100)
            return after_fees * obj.conversion_rate
        return None

    def create(self, validated_data):
        fee_config = FeeConfiguration.objects.first()
        if fee_config:
            validated_data['fee_percentage'] = fee_config.fee_percentage
        
        amount_sender = validated_data['amount_sender']
        fee_percentage = validated_data.get('fee_percentage', 12)
        fee_amount = (amount_sender * fee_percentage) / 100
        amount_after_fees = amount_sender - fee_amount
        
        validated_data['fee_amount'] = fee_amount
        validated_data['amount_after_fees'] = amount_after_fees
        
        rate = get_exchange_rate(
            validated_data['currency_sender'], 
            validated_data['currency_receiver']
        )
        if rate:
            validated_data['conversion_rate'] = rate
            validated_data['amount_receiver'] = amount_after_fees * rate
        
        return Transaction.objects.create(**validated_data)
