from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    # Put more specific patterns FIRST
    path('profile/edit/', views.edit_profile, name='edit_profile'),  # This must come before the username pattern
    path('profile/<str:username>/', views.profile_view, name='profile'),
    
    # Other URLs
    path('dashboard/', views.dashboard, name='dashboard'),
    path('verify-phone/', views.verify_phone, name='verify_phone'),
    path('verify-phone/confirm/', views.verify_phone_confirm, name='verify_phone_confirm'),
    path('wallet-settings/', views.wallet_settings, name='wallet_settings'),
    path('referrals/', views.referral_program, name='referral_program'),
    path('api/update-earnings/', views.update_earnings, name='update_earnings'),
    
    # Activation URLs
    path('activation-required/', views.activation_required, name='activation_required'),
    path('activate/', views.activate_account, name='activate_account'),
    path('activation-success/', views.activation_success, name='activation_success'),
    path('activation-cancel/', views.activation_cancel, name='activation_cancel'),
]