from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
import logging
from transactions.models import Transaction
from payments.services.momo_status import check_transfer_status

logger = logging.getLogger(__name__)

@api_view(['POST'])
@permission_classes([AllowAny])
def momo_callback(request):
    """Webhook callback de MTN MoMo"""
    logger.info(f"Callback MoMo reçu: {request.data}")
    
    # Traiter le callback selon documentation MTN
    # TODO: Implémenter la logique de callback
    
    return Response({"status": "received"}, status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_payment_status(request, reference_id):
    """Vérifier statut paiement MoMo"""
    status_result = check_transfer_status(reference_id)
    
    # Trouver la transaction associée
    transaction = Transaction.objects.filter(momo_reference_id=reference_id).first()
    
    return Response({
        'reference_id': str(reference_id),
        'status': status_result,
        'transaction_id': transaction.id if transaction else None
    })
