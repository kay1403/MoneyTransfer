import requests
import logging
from django.conf import settings
from .momo_auth import get_access_token

logger = logging.getLogger(__name__)

def check_transfer_status(reference_id):
    """GET /disbursement/v1_0/transfer/{referenceId}"""
    try:
        token = get_access_token()
        
        url = f"{settings.MOMO_BASE_URL}/disbursement/v1_0/transfer/{reference_id}"
        
        headers = {
            'Authorization': f'Bearer {token}',
            'X-Target-Environment': settings.MOMO_TARGET_ENVIRONMENT,
            'Ocp-Apim-Subscription-Key': settings.MOMO_SUBSCRIPTION_KEY
        }
        
        response = requests.get(url, headers=headers, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            status = data.get('status')
            logger.info(f"Statut transfer {reference_id}: {status}")
            return status
        elif response.status_code == 404:
            logger.warning(f"Transfer {reference_id} non trouvé")
            return 'PENDING'
        else:
            logger.error(f"Erreur statut: {response.status_code}")
            return 'PENDING'
            
    except Exception as e:
        logger.exception(f"Exception vérification statut: {e}")
        return 'PENDING'
