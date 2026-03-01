from django.urls import path
from . import views

app_name = 'signals'

urlpatterns = [
    path('', views.signal_list, name='list'),
    path('create/', views.create_signal, name='create'),
    path('<int:signal_id>/', views.signal_detail, name='detail'),
    path('<int:signal_id>/edit/', views.edit_signal, name='edit'),
    path('<int:signal_id>/delete/', views.delete_signal, name='delete'),
    path('<int:signal_id>/like/', views.like_signal, name='like'),
    path('<int:signal_id>/comment/', views.add_comment, name='add_comment'),
    path('<int:signal_id>/purchase/', views.purchase_signal, name='purchase'),  # Add this line
    path('<int:signal_id>/tip/', views.tip_signal, name='tip'),
    path('<int:signal_id>/update-status/', views.update_signal_status, name='update_status'),
    path('comment/<int:comment_id>/like/', views.like_comment, name='like_comment'),
    path('comment/<int:comment_id>/delete/', views.delete_comment, name='delete_comment'),
    path('my-signals/', views.my_signals, name='my_signals'),
    path('api/latest/', views.get_latest_signals, name='api_latest'),
    path('alerts/', views.alerts_list, name='alerts'),
    path('alerts/create/', views.create_alert, name='create_alert'),
    path('alerts/<int:alert_id>/delete/', views.delete_alert, name='delete_alert'),
]