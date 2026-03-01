from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.utils import timezone
from decimal import Decimal
import ccxt
import json
from .models import TradingPair, PriceHistory, UserTrade, Watchlist, TradingStrategy
from .forms import UserTradeForm, CloseTradeForm, WatchlistForm, TradingStrategyForm, BacktestForm
def trading_chart(request, symbol='BTCUSDT'):
    interval = request.GET.get('interval', '15')
    theme = request.GET.get('theme', 'dark')
    
    # Map intervals to TradingView format
    interval_map = {
        '1': '1', '5': '5', '15': '15', '30': '30',
        '60': '60', '240': '240', '1D': '1D', '1W': '1W'
    }
    
    context = {
        'symbol': symbol,
        'interval': interval_map.get(interval, '15'),
        'theme': theme,
    }
    return render(request, 'trading/chart.html', context)

@login_required
def open_trade(request):
    if request.method == 'POST':
        form = UserTradeForm(request.POST)
        if form.is_valid():
            trade = form.save(commit=False)
            trade.user = request.user
            trade.save()
            messages.success(request, 'Trade opened successfully!')
            return redirect('trading:active_trades')
    else:
        form = UserTradeForm()
    
    return render(request, 'trading/open_trade.html', {'form': form})

@login_required
def active_trades(request):
    trades = UserTrade.objects.filter(user=request.user, status='OPEN').order_by('-created_at')
    
    # Calculate current PnL for each trade
    for trade in trades:
        # In production, get current price from exchange
        current_price = get_current_price(trade.symbol)
        if current_price:
            pnl, pnl_percentage = trade.calculate_pnl(Decimal(str(current_price)))
            trade.current_pnl = pnl
            trade.current_pnl_percentage = pnl_percentage
    
    context = {
        'trades': trades,
    }
    return render(request, 'trading/active_trades.html', context)

@login_required
def trade_history(request):
    trades = UserTrade.objects.filter(user=request.user, status='CLOSED').order_by('-exit_time')
    
    paginator = Paginator(trades, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Calculate statistics
    total_trades = trades.count()
    winning_trades = trades.filter(pnl__gt=0).count()
    losing_trades = trades.filter(pnl__lt=0).count()
    total_pnl = sum(trade.pnl for trade in trades if trade.pnl)
    win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
    
    context = {
        'page_obj': page_obj,
        'total_trades': total_trades,
        'winning_trades': winning_trades,
        'losing_trades': losing_trades,
        'total_pnl': total_pnl,
        'win_rate': win_rate,
    }
    return render(request, 'trading/trade_history.html', context)

@login_required
def close_trade(request, trade_id):
    trade = get_object_or_404(UserTrade, id=trade_id, user=request.user, status='OPEN')
    
    if request.method == 'POST':
        form = CloseTradeForm(request.POST)
        if form.is_valid():
            exit_price = form.cleaned_data['exit_price']
            trade.exit_price = exit_price
            trade.exit_time = timezone.now()
            
            # Calculate PnL
            pnl, pnl_percentage = trade.calculate_pnl(exit_price)
            trade.pnl = pnl
            trade.pnl_percentage = pnl_percentage
            trade.status = 'CLOSED'
            trade.notes += f"\nClosed at {exit_price}. Notes: {form.cleaned_data['notes']}"
            trade.save()
            
            messages.success(request, f'Trade closed! PnL: ${pnl:.2f} ({pnl_percentage:.2f}%)')
            return redirect('trading:trade_history')
    else:
        form = CloseTradeForm()
        # Get current price
        current_price = get_current_price(trade.symbol)
        if current_price:
            form.fields['exit_price'].initial = current_price
    
    return render(request, 'trading/close_trade.html', {'form': form, 'trade': trade})

@login_required
def edit_trade(request, trade_id):
    trade = get_object_or_404(UserTrade, id=trade_id, user=request.user)
    
    if request.method == 'POST':
        form = UserTradeForm(request.POST, instance=trade)
        if form.is_valid():
            form.save()
            messages.success(request, 'Trade updated successfully!')
            return redirect('trading:trade_history')
    else:
        form = UserTradeForm(instance=trade)
    
    return render(request, 'trading/edit_trade.html', {'form': form, 'trade': trade})

@login_required
def delete_trade(request, trade_id):
    trade = get_object_or_404(UserTrade, id=trade_id, user=request.user)
    
    if request.method == 'POST':
        trade.delete()
        messages.success(request, 'Trade deleted successfully!')
        return redirect('trading:trade_history')
    
    return render(request, 'trading/delete_trade.html', {'trade': trade})

@login_required
def watchlist_view(request):
    watchlists = Watchlist.objects.filter(user=request.user)
    
    if request.method == 'POST':
        form = WatchlistForm(request.POST)
        if form.is_valid():
            watchlist = form.save(commit=False)
            watchlist.user = request.user
            watchlist.save()
            messages.success(request, 'Watchlist created successfully!')
            return redirect('trading:watchlist')
    else:
        form = WatchlistForm()
    
    # Get current prices for watchlist items
    watchlist_data = []
    for watchlist in watchlists:
        symbols_data = []
        for symbol in watchlist.symbols:
            price = get_current_price(symbol)
            change_24h = get_24h_change(symbol)
            symbols_data.append({
                'symbol': symbol,
                'price': price,
                'change': change_24h,
            })
        watchlist_data.append({
            'watchlist': watchlist,
            'symbols': symbols_data,
        })
    
    context = {
        'watchlist_data': watchlist_data,
        'form': form,
    }
    return render(request, 'trading/watchlist.html', context)

@login_required
def delete_watchlist(request, watchlist_id):
    watchlist = get_object_or_404(Watchlist, id=watchlist_id, user=request.user)
    
    if request.method == 'POST':
        watchlist.delete()
        messages.success(request, 'Watchlist deleted successfully!')
        return redirect('trading:watchlist')
    
    return render(request, 'trading/delete_watchlist.html', {'watchlist': watchlist})

@login_required
def strategies_list(request):
    strategies = TradingStrategy.objects.filter(
        models.Q(user=request.user) | models.Q(is_public=True)
    ).order_by('-created_at')
    
    context = {
        'strategies': strategies,
    }
    return render(request, 'trading/strategies.html', context)

@login_required
def create_strategy(request):
    if request.method == 'POST':
        form = TradingStrategyForm(request.POST)
        if form.is_valid():
            strategy = form.save(commit=False)
            strategy.user = request.user
            strategy.save()
            messages.success(request, 'Strategy created successfully!')
            return redirect('trading:strategies')
    else:
        form = TradingStrategyForm()
    
    return render(request, 'trading/create_strategy.html', {'form': form})

@login_required
def strategy_detail(request, strategy_id):
    strategy = get_object_or_404(TradingStrategy, id=strategy_id)
    
    # Check if user has permission to view
    if not strategy.is_public and strategy.user != request.user:
        messages.error(request, 'You do not have permission to view this strategy')
        return redirect('trading:strategies')
    
    context = {
        'strategy': strategy,
        'trades': UserTrade.objects.filter(strategy=strategy).order_by('-created_at')[:20],
    }
    return render(request, 'trading/strategy_detail.html', context)

@login_required
def backtest(request):
    if request.method == 'POST':
        form = BacktestForm(request.POST)
        if form.is_valid():
            # Run backtest
            results = run_backtest(
                form.cleaned_data['symbol'],
                form.cleaned_data['timeframe'],
                form.cleaned_data['start_date'],
                form.cleaned_data['end_date'],
                form.cleaned_data['initial_capital']
            )
            
            return render(request, 'trading/backtest_results.html', {'results': results})
    else:
        form = BacktestForm()
    
    return render(request, 'trading/backtest.html', {'form': form})

# API Views
@csrf_exempt
def get_current_price_api(request, symbol):
    try:
        price = get_current_price(symbol)
        if price:
            return JsonResponse({
                'success': True,
                'symbol': symbol,
                'price': float(price),
                'timestamp': timezone.now().isoformat()
            })
        return JsonResponse({'success': False, 'error': 'Price not available'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@csrf_exempt
def get_klines(request):
    symbol = request.GET.get('symbol', 'BTCUSDT')
    interval = request.GET.get('interval', '15m')
    limit = int(request.GET.get('limit', 100))
    
    try:
        exchange = ccxt.binance()
        klines = exchange.fetch_ohlcv(symbol, interval, limit=limit)
        
        data = []
        for kline in klines:
            data.append({
                'timestamp': kline[0],
                'open': kline[1],
                'high': kline[2],
                'low': kline[3],
                'close': kline[4],
                'volume': kline[5]
            })
        
        return JsonResponse({'success': True, 'data': data})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

# Helper functions
def get_current_price(symbol):
    try:
        exchange = ccxt.binance()
        ticker = exchange.fetch_ticker(symbol)
        return ticker['last']
    except:
        return None

def get_24h_change(symbol):
    try:
        exchange = ccxt.binance()
        ticker = exchange.fetch_ticker(symbol)
        return ticker['percentage']
    except:
        return 0

def run_backtest(symbol, timeframe, start_date, end_date, initial_capital):
    # This is a simplified backtest function
    # In production, you'd implement proper backtesting logic
    
    # Mock results
    results = {
        'symbol': symbol,
        'timeframe': timeframe,
        'start_date': start_date,
        'end_date': end_date,
        'initial_capital': initial_capital,
        'final_capital': initial_capital * 1.25,  # Mock 25% return
        'total_trades': 45,
        'winning_trades': 28,
        'losing_trades': 17,
        'win_rate': 62.22,
        'max_drawdown': 12.5,
        'sharpe_ratio': 1.8,
        'profit_factor': 1.95,
    }
    
    return results