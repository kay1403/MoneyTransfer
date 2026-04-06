import uuid
import requests
import logging
from django.conf import settings
from .momo_auth import get_access_token

logger = logging.getLogger(__name__)

def send_transfer(transaction):
    """POST /disbursement/v1_0/transfer selon documentation MTN"""
    try:
        token = get_access_token()
        reference_id = str(uuid.uuid4())
        
        url = f"{settings.MOMO_BASE_URL}/disbursement/v1_0/transfer"
        
        headers = {
            'Authorization': f'Bearer {token}',
            'X-Reference-Id': reference_id,
            'X-Target-Environment': settings.MOMO_TARGET_ENVIRONMENT,
            'Ocp-Apim-Subscription-Key': settings.MOMO_SUBSCRIPTION_KEY,
            'Content-Type': 'application/json'
        }
        
        # Nettoyer le numéro de téléphone (enlever + ou espaces)
        phone_number = transaction.receiver.phone_number
        if phone_number.startswith('+'):
            phone_number = phone_number[1:]
        phone_number = ''.join(filter(str.isdigit, phone_number))
        
        body = {
            "amount": str(transaction.amount_receiver),
            "currency": transaction.currency_receiver,
            "externalId": str(transaction.id),
            "payee": {
                "partyIdType": "MSISDN",
                "partyId": phone_number
            },
            "payerMessage": f"Transfert MoneyTransfer #{transaction.id}",
            "payeeNote": "Vous avez reçu un transfert d'argent",
            "transferType": "CUSTOM_PAYMENT"
        }
        
        logger.info(f"Envoi transfer MoMo: {body}")
        
        response = requests.post(url, headers=headers, json=body, timeout=30)
        
        if response.status_code == 202:
            logger.info(f"Transfer MoMo accepté, reference_id: {reference_id}")
            return {'status': 'PENDING', 'reference_id': reference_id}
        else:
            logger.error(f"Erreur MoMo: {response.status_code} - {response.text}")
            return {'status': 'FAILED', 'error': response.text}
            
    except Exception as e:
        logger.exception(f"Exception lors du transfer MoMo: {e}")
        return {'status': 'FAILED', 'error': str(e)}
