from django.urls import path
from . import views

app_name = 'trading'

urlpatterns = [
    # Chart
    path('chart/', views.trading_chart, name='trading_chart'),
    path('chart/<str:symbol>/', views.trading_chart, name='trading_chart_symbol'),
    
    # Trades
    path('open/', views.open_trade, name='open_trade'),
    path('active/', views.active_trades, name='active_trades'),
    path('history/', views.trade_history, name='trade_history'),
    path('close/<int:trade_id>/', views.close_trade, name='close_trade'),
    path('edit/<int:trade_id>/', views.edit_trade, name='edit_trade'),
    path('delete/<int:trade_id>/', views.delete_trade, name='delete_trade'),
    
    # Watchlist
    path('watchlist/', views.watchlist_view, name='watchlist'),
    path('watchlist/delete/<int:watchlist_id>/', views.delete_watchlist, name='delete_watchlist'),
    
    # Strategies
    path('strategies/', views.strategies_list, name='strategies'),
    path('strategies/create/', views.create_strategy, name='create_strategy'),
    path('strategies/<int:strategy_id>/', views.strategy_detail, name='strategy_detail'),
    
    # Backtest
    path('backtest/', views.backtest, name='backtest'),
    
    # API
    path('api/price/<str:symbol>/', views.get_current_price_api, name='api_price'),
    path('api/klines/', views.get_klines, name='api_klines'),
]