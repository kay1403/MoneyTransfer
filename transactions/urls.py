from django.urls import path
from .views import TransactionCreateView, TransactionListView, TransactionConfirmView, TransactionReceiptView
from .views_fees import GetFeeInfoView
from .views_validation import ValidateTransactionView, SimulateTransactionView

urlpatterns = [
    # Transactions
    path('', TransactionListView.as_view(), name='transaction-list'),
    path('create/', TransactionCreateView.as_view(), name='transaction-create'),
    path('<int:pk>/confirm/', TransactionConfirmView.as_view(), name='transaction-confirm'),
    path('receipt/<int:pk>/', TransactionReceiptView.as_view(), name='transaction-receipt'),
    
    # Frais
    path('fees/info/', GetFeeInfoView.as_view(), name='fee-info'),
    
    # Validation des montants
    path('validate/', ValidateTransactionView.as_view(), name='validate-transaction'),
    path('simulate/', SimulateTransactionView.as_view(), name='simulate-transaction'),
]