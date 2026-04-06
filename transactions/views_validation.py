from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from decimal import Decimal, ROUND_HALF_UP
from .models import FeeConfiguration
from .utils import get_exchange_rate

class ValidateTransactionView(APIView):
    """
    API de validation AVANT création de transaction
    Vérifie que les montants sont cohérents avec les frais
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        data = request.data
        receiver_amount = Decimal(str(data.get('receiver_amount', 0)))
        sender_amount = Decimal(str(data.get('sender_amount', 0)))
        from_currency = data.get('from_currency', 'XAF')
        to_currency = data.get('to_currency', 'RWF')
        
        # Récupérer la configuration des frais
        fee_config = FeeConfiguration.objects.first()
        fee_percentage = fee_config.fee_percentage if fee_config else Decimal('12.00')
        
        # Calculer le montant correct que le sender DOIT envoyer
        # pour que le receiver recoive receiver_amount APRÈS frais
        correct_sender_amount = receiver_amount / (1 - fee_percentage / 100)
        correct_sender_amount = correct_sender_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        # Tolérance de 1 unité (pour éviter les problèmes d'arrondi)
        tolerance = Decimal('1.00')
        is_valid = abs(sender_amount - correct_sender_amount) <= tolerance
        
        # Calcul du taux de conversion si demandé
        rate = get_exchange_rate(from_currency, to_currency) if from_currency != to_currency else Decimal('1')
        converted_amount = None
        if rate:
            converted_amount = (sender_amount - (sender_amount * fee_percentage / 100)) * rate
            converted_amount = converted_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        response_data = {
            'is_valid': is_valid,
            'validation': {
                'status': 'OK' if is_valid else 'INVALID',
                'message': self._get_validation_message(is_valid, sender_amount, correct_sender_amount)
            },
            'fee_percentage': float(fee_percentage),
            'user_input': {
                'sender_amount': float(sender_amount),
                'receiver_amount': float(receiver_amount),
                'from_currency': from_currency,
                'to_currency': to_currency
            },
            'calculations': {
                'required_sender_amount': float(correct_sender_amount),
                'difference': float(abs(sender_amount - correct_sender_amount)),
                'fee_amount': float(sender_amount * fee_percentage / 100),
                'amount_after_fees': float(sender_amount - (sender_amount * fee_percentage / 100))
            }
        }
        
        # Ajouter la conversion si disponible
        if rate and converted_amount:
            response_data['calculations']['exchange_rate'] = float(rate)
            response_data['calculations']['converted_receiver_amount'] = float(converted_amount)
        
        return Response(response_data, status=status.HTTP_200_OK)
    
    def _get_validation_message(self, is_valid, sender_amount, correct_amount):
        if is_valid:
            return "✅ Montant valide ! La transaction peut être effectuée."
        
        diff = abs(sender_amount - correct_amount)
        if sender_amount < correct_amount:
            return f"❌ Montant insuffisant. Pour que le receiver reçoive le montant souhaité, vous devez envoyer {correct_amount} (incluant {float(correct_amount - (correct_amount / (1 + 12/100))):.2f} de frais). Il manque {diff:.2f}."
        else:
            return f"⚠️ Montant trop élevé. Le receiver recevra plus que prévu. Montant correct: {correct_amount}"


class SimulateTransactionView(APIView):
    """
    API de simulation - calcule automatiquement le montant à envoyer
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        receiver_amount = Decimal(str(request.data.get('receiver_amount', 0)))
        from_currency = request.data.get('from_currency', 'XAF')
        to_currency = request.data.get('to_currency', 'RWF')
        
        if receiver_amount <= 0:
            return Response({'error': 'Montant invalide'}, status=status.HTTP_400_BAD_REQUEST)
        
        fee_config = FeeConfiguration.objects.first()
        fee_percentage = fee_config.fee_percentage if fee_config else Decimal('12.00')
        
        # Calculer le montant à envoyer
        sender_amount = receiver_amount / (1 - fee_percentage / 100)
        sender_amount = sender_amount.quantize(Decimal('0.01'))
        
        fees = sender_amount * fee_percentage / 100
        amount_after_fees = sender_amount - fees
        
        # Conversion
        rate = get_exchange_rate(from_currency, to_currency)
        converted_to_receiver = None
        if rate and from_currency != to_currency:
            converted_to_receiver = amount_after_fees * rate
            converted_to_receiver = converted_to_receiver.quantize(Decimal('0.01'))
        
        return Response({
            'receiver_wants': float(receiver_amount),
            'must_send': float(sender_amount),
            'fees': float(fees),
            'amount_after_fees': float(amount_after_fees),
            'exchange_rate': float(rate) if rate else None,
            'receiver_will_get': float(converted_to_receiver) if converted_to_receiver else float(amount_after_fees),
            'currency': to_currency if converted_to_receiver else from_currency,
            'formula': f"{receiver_amount} × (1 + {fee_percentage}%) = {sender_amount}"
        })
