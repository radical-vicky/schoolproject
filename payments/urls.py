from django.urls import path, re_path
from . import views

app_name = 'payments'

urlpatterns = [
    path('deposit/', views.deposit_view, name='deposit'),
    path('withdraw/', views.withdraw_view, name='withdraw'),
    path('transactions/', views.transaction_history, name='transactions'),
    path('methods/', views.payment_methods, name='payment_methods'),
    path('methods/add/', views.add_payment_method, name='add_payment_method'),
    path('methods/<int:method_id>/delete/', views.delete_payment_method, name='delete_payment_method'),
    path('methods/<int:method_id>/default/', views.set_default_method, name='set_default_method'),
    path('mpesa/callback/', views.mpesa_callback, name='mpesa_callback'),
    # Use re_path to accept decimals
    re_path(r'^mpesa/payment/(?P<amount>[\d.]+)/$', views.mpesa_payment, name='mpesa_payment'),
    path('paypal/success/', views.paypal_success, name='paypal_success'),
    path('paypal/cancel/', views.paypal_cancel, name='paypal_cancel'),
    path('admin/revenue/', views.admin_revenue_dashboard, name='admin_revenue'),
    path('admin/commissions/', views.admin_commissions_dashboard, name='admin_commissions'),
]