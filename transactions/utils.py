import requests
from PIL import Image
import pytesseract
from io import BytesIO
from reportlab.pdfgen import canvas
from django.http import FileResponse
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
import logging

logger = logging.getLogger(__name__)

def get_exchange_rate(from_currency: str, to_currency: str):
    """Récupère le taux de change via API externe"""
    try:
        url = f'https://api.exchangerate.host/convert?from={from_currency}&to={to_currency}&amount=1'
        response = requests.get(url, timeout=10)
        data = response.json()
        if data.get('success'):
            return float(data['result'])
    except Exception as e:
        logger.error(f"Erreur taux de change: {e}")
    
    # Fallback rates
    fallback = {
        ('XAF', 'RWF'): 1.50,
        ('RWF', 'XAF'): 0.66,
        ('USD', 'RWF'): 1100,
        ('EUR', 'RWF'): 1200,
    }
    return fallback.get((from_currency, to_currency), 1.0)

def verify_proof(proof_path, amount_expected):
    """Vérifie le reçu via OCR (optionnel)"""
    try:
        img = Image.open(proof_path)
        text = pytesseract.image_to_string(img)
        return str(amount_expected) in text
    except Exception as e:
        logger.error(f"Erreur OCR: {e}")
        return False

def send_transaction_notification(transaction):
    """Envoie notification WebSocket"""
    try:
        channel_layer = get_channel_layer()
        
        # Notification pour le receiver
        message_receiver = f"💰 Vous avez reçu {transaction.amount_receiver} {transaction.currency_receiver} de {transaction.sender.username}"
        async_to_sync(channel_layer.group_send)(
            f"user_{transaction.receiver.id}",
            {"type": "send_notification", "message": message_receiver}
        )
        
        # Notification pour le sender
        message_sender = f"✅ Votre transfert de {transaction.amount_sender} {transaction.currency_sender} à {transaction.receiver.username} a été traité"
        async_to_sync(channel_layer.group_send)(
            f"user_{transaction.sender.id}",
            {"type": "send_notification", "message": message_sender}
        )
    except Exception as e:
        logger.error(f"Erreur envoi notification: {e}")

def generate_receipt(transaction):
    """Génère un reçu PDF"""
    buffer = BytesIO()
    p = canvas.Canvas(buffer)
    
    y = 800
    p.drawString(100, y, f"=" * 50)
    p.drawString(100, y - 20, f"REÇU DE TRANSFERT MONEYTRANSFER")
    p.drawString(100, y - 40, f"=" * 50)
    p.drawString(100, y - 70, f"Transaction ID: {transaction.id}")
    p.drawString(100, y - 90, f"Date: {transaction.created_at.strftime('%d/%m/%Y %H:%M')}")
    p.drawString(100, y - 120, f"Expéditeur: {transaction.sender.username}")
    p.drawString(100, y - 140, f"Destinataire: {transaction.receiver.username}")
    p.drawString(100, y - 170, f"Montant envoyé: {transaction.amount_sender} {transaction.currency_sender}")
    p.drawString(100, y - 190, f"Montant reçu: {transaction.amount_receiver} {transaction.currency_receiver}")
    p.drawString(100, y - 210, f"Taux de change: {transaction.conversion_rate}")
    p.drawString(100, y - 240, f"Statut: {transaction.status}")
    
    if transaction.momo_status == 'SUCCESSFUL':
        p.drawString(100, y - 260, f"Référence MoMo: {transaction.momo_reference_id}")
    
    p.drawString(100, y - 300, f"=" * 50)
    p.drawString(100, y - 320, f"Merci d'utiliser MoneyTransfer!")
    
    p.showPage()
    p.save()
    buffer.seek(0)
    
    return FileResponse(buffer, as_attachment=True, filename=f'receipt_{transaction.id}.pdf')
