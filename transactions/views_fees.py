from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from decimal import Decimal
from .models import FeeConfiguration
from .utils import get_exchange_rate

class GetFeeInfoView(APIView):
    """API pour que le client voit les frais avant d'initier une transaction"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        fee_config = FeeConfiguration.objects.first()
        fee_percentage = fee_config.fee_percentage if fee_config else Decimal('12.00')
        
        return Response({
            'fee_percentage': float(fee_percentage),
            'description': f'Frais de transaction: {fee_percentage}% du montant envoyé',
            'example': {
                'amount_sent': 10000,
                'fees': float(10000 * fee_percentage / 100),
                'amount_after_fees': float(10000 - (10000 * fee_percentage / 100))
            }
        })
    
    def post(self, request):
        """Calcule les frais pour un montant et une devise donnés"""
        amount = Decimal(str(request.data.get('amount', 0)))
        from_currency = request.data.get('from_currency', 'XAF')
        to_currency = request.data.get('to_currency', 'RWF')
        
        if amount <= 0:
            return Response({'error': 'Montant invalide'}, status=status.HTTP_400_BAD_REQUEST)
        
        fee_config = FeeConfiguration.objects.first()
        fee_percentage = fee_config.fee_percentage if fee_config else Decimal('12.00')
        
        fees = (amount * fee_percentage) / 100
        amount_after_fees = amount - fees
        
        # Taux de conversion
        rate = get_exchange_rate(from_currency, to_currency)
        if rate:
            receiver_amount = amount_after_fees * rate
        else:
            receiver_amount = None
        
        return Response({
            'amount_sent': float(amount),
            'currency_sent': from_currency,
            'fee_percentage': float(fee_percentage),
            'fee_amount': float(fees),
            'amount_after_fees': float(amount_after_fees),
            'exchange_rate': float(rate) if rate else None,
            'estimated_receiver_amount': float(receiver_amount) if receiver_amount else None,
            'currency_receiver': to_currency,
            'calculation': f"{amount} {from_currency} - {fee_percentage}% = {amount_after_fees} {from_currency} → {receiver_amount} {to_currency}"
        })
