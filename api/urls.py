from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'signals', views.TradingSignalViewSet, basename='signal')
router.register(r'posts', views.PostViewSet, basename='post')
router.register(r'trades', views.UserTradeViewSet, basename='trade')
router.register(r'transactions', views.TransactionViewSet, basename='transaction')

urlpatterns = [
    path('', include(router.urls)),
    path('auth/', include('rest_framework.urls')),
    path('market/prices/', views.get_market_prices, name='market_prices'),
    path('market/price/<str:symbol>/', views.get_price, name='api_price'),
    path('user/balance/', views.get_user_balance, name='user_balance'),
    path('user/stats/', views.get_user_stats, name='user_stats'),
    path('payments/mpesa/stk-push/', views.mpesa_stk_push, name='mpesa_stk_push'),
    path('payments/mpesa/callback/', views.mpesa_callback, name='mpesa_callback'),
    path('payments/paypal/create/', views.create_paypal_payment, name='create_paypal_payment'),
    path('payments/paypal/execute/', views.execute_paypal_payment, name='execute_paypal_payment'),
    path('payments/crypto/create/', views.create_crypto_payment, name='create_crypto_payment'),
    path('payments/crypto/verify/', views.verify_crypto_payment, name='verify_crypto_payment'),
]