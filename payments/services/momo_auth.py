import requests
import base64
from django.conf import settings
from django.core.cache import cache
import logging

logger = logging.getLogger(__name__)

def get_access_token():
    """Génère token OAuth2 selon documentation MTN MoMo"""
    cache_key = 'momo_access_token'
    token = cache.get(cache_key)
    if token:
        return token
    
    url = f"{settings.MOMO_BASE_URL}/token"
    credentials = f"{settings.MOMO_API_USER}:{settings.MOMO_API_KEY}"
    encoded = base64.b64encode(credentials.encode()).decode()
    
    headers = {
        'Authorization': f'Basic {encoded}',
        'Ocp-Apim-Subscription-Key': settings.MOMO_SUBSCRIPTION_KEY
    }
    
    try:
        response = requests.post(url, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        token = data['access_token']
        expires_in = data.get('expires_in', 3600)
        
        # Cache avec 1 minute de marge
        cache.set(cache_key, token, timeout=expires_in - 60)
        
        logger.info("Token MoMo généré avec succès")
        return token
        
    except requests.RequestException as e:
        logger.error(f"Erreur génération token MoMo: {e}")
        raise Exception(f"Impossible d'obtenir token MoMo: {e}")
