cat > transactions/tasks.py << 'EOF'
from celery import shared_task
from django.core.cache import cache
from decimal import Decimal
import logging
import requests

from .models import Transaction, Notification
from payments.services.momo_auth import get_access_token
from payments.services.momo_transfer import send_transfer
from payments.services.momo_status import check_transfer_status

logger = logging.getLogger(__name__)

def get_exchange_rate(from_currency, to_currency):
    """Récupère le taux de change via API externe"""
    try:
        # Utiliser exchangerate.host (gratuit)
        url = f"https://api.exchangerate.host/convert?from={from_currency}&to={to_currency}&amount=1"
        response = requests.get(url, timeout=10)
        data = response.json()
        if data.get('success'):
            return Decimal(str(data['result']))
    except Exception as e:
        logger.error(f"Erreur taux de change: {e}")
    
    # Fallback rates
    fallback_rates = {
        ('XAF', 'RWF'): Decimal('1.50'),
        ('RWF', 'XAF'): Decimal('0.66'),
        ('USD', 'RWF'): Decimal('1100'),
        ('EUR', 'RWF'): Decimal('1200'),
    }
    return fallback_rates.get((from_currency, to_currency), Decimal('1'))


@shared_task(bind=True, max_retries=3)
def process_momo_payment(self, transaction_id):
    """Tâche principale pour envoyer le paiement MoMo"""
    try:
        transaction = Transaction.objects.get(id=transaction_id)
        logger.info(f"Processing payment for transaction {transaction_id}")
        
        # 1. Vérifier si déjà payé
        if transaction.status == 'PAID':
            logger.info(f"Transaction {transaction_id} déjà payée")
            return {'status': 'ALREADY_PAID'}
        
        # 2. Calculer conversion sur le montant APRÈS FRAIS
        if not transaction.amount_receiver or not transaction.conversion_rate:
            rate = get_exchange_rate(transaction.currency_sender, transaction.currency_receiver)
            transaction.conversion_rate = rate
            
            # ✅ IMPORTANT: Utiliser amount_after_fees (montant après déduction des frais)
            # au lieu de amount_sender (montant brut envoyé par le sender)
            if transaction.amount_after_fees:
                transaction.amount_receiver = transaction.amount_after_fees * rate
            else:
                # Fallback: calculer les frais si non existants
                fee_amount = (transaction.amount_sender * transaction.fee_percentage) / 100
                amount_after_fees = transaction.amount_sender - fee_amount
                transaction.amount_receiver = amount_after_fees * rate
            
            transaction.amount_receiver = transaction.amount_receiver.quantize(Decimal('0.01'))
            transaction.save()
            logger.info(f"Taux appliqué: {rate}, montant après frais: {transaction.amount_after_fees}, "
                       f"montant receiver: {transaction.amount_receiver}")
        
        # 3. Envoyer à MoMo (le montant envoyé est amount_receiver)
        result = send_transfer(transaction)
        
        if result.get('status') == 'PENDING':
            transaction.momo_reference_id = result['reference_id']
            transaction.momo_status = 'PENDING'
            transaction.save()
            
            # 4. Vérification différée
            check_momo_status.apply_async(
                args=[transaction_id, str(result['reference_id'])],
                countdown=10
            )
            return {'status': 'PENDING', 'reference_id': str(result['reference_id'])}
        else:
            transaction.momo_status = 'FAILED'
            transaction.save()
            logger.error(f"MoMo transfer failed: {result}")
            
            if self.request.retries < self.max_retries:
                raise self.retry(countdown=120)
            return {'status': 'FAILED', 'error': result.get('error')}
            
    except Transaction.DoesNotExist:
        logger.error(f"Transaction {transaction_id} n'existe pas")
        return {'status': 'ERROR', 'error': 'Transaction not found'}
    except Exception as e:
        logger.exception(f"Erreur inattendue: {e}")
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=120)
        return {'status': 'ERROR', 'error': str(e)}


@shared_task
def check_momo_status(transaction_id, reference_id):
    """Vérifie le statut du paiement MoMo"""
    try:
        transaction = Transaction.objects.get(id=transaction_id)
        status = check_transfer_status(reference_id)
        
        if status == 'SUCCESSFUL':
            transaction.momo_status = 'SUCCESSFUL'
            transaction.status = 'PAID'
            transaction.save()
            logger.info(f"Transaction {transaction_id} payée avec succès! "
                       f"Montant reçu par le receiver: {transaction.amount_receiver} {transaction.currency_receiver}")
            
            # Créer notification pour le receiver
            Notification.objects.create(
                user=transaction.receiver,
                transaction=transaction,
                message=f"✅ Vous avez reçu {transaction.amount_receiver} {transaction.currency_receiver} de {transaction.sender.username} (frais: {transaction.fee_percentage}%)"
            )
            
            # Créer notification pour le sender
            Notification.objects.create(
                user=transaction.sender,
                transaction=transaction,
                message=f"✅ Votre transfert de {transaction.amount_sender} {transaction.currency_sender} à {transaction.receiver.username} a été complété. Frais: {transaction.fee_amount} {transaction.currency_sender} ({transaction.fee_percentage}%)"
            )
            
            # Envoyer WebSocket
            try:
                from .utils import send_transaction_notification
                send_transaction_notification(transaction)
            except Exception as ws_error:
                logger.warning(f"WebSocket non disponible: {ws_error}")
            
        elif status == 'FAILED':
            transaction.momo_status = 'FAILED'
            transaction.save()
            logger.warning(f"Transaction {transaction_id} échouée")
            
            # Retenter plus tard
            process_momo_payment.apply_async(args=[transaction_id], countdown=300)
            
        else:  # PENDING
            # Re-vérifier après 30 secondes
            check_momo_status.apply_async(
                args=[transaction_id, reference_id],
                countdown=30
            )
            
    except Transaction.DoesNotExist:
        logger.error(f"Transaction {transaction_id} introuvable")
    except Exception as e:
        logger.exception(f"Erreur vérification statut: {e}")
EOF