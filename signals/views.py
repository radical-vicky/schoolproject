from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q
from .models import TradingSignal, SignalComment, SignalAlert,SignalPurchase, SignalPackage
from .forms import TradingSignalForm, SignalCommentForm, SignalAlertForm, SignalSearchForm
import json

def signal_list(request):
    signals = TradingSignal.objects.filter(status='ACTIVE').select_related('created_by').prefetch_related('likes')
    
    # Search/filter
    search_form = SignalSearchForm(request.GET)
    if search_form.is_valid():
        symbol = search_form.cleaned_data.get('symbol')
        position_type = search_form.cleaned_data.get('position_type')
        timeframe = search_form.cleaned_data.get('timeframe')
        status = search_form.cleaned_data.get('status')
        min_strength = search_form.cleaned_data.get('min_strength')
        
        if symbol:
            signals = signals.filter(symbol=symbol)
        if position_type:
            signals = signals.filter(position_type=position_type)
        if timeframe:
            signals = signals.filter(timeframe=timeframe)
        if status:
            signals = signals.filter(status=status)
        if min_strength:
            signals = signals.filter(signal_strength__gte=min_strength)
    
    # Pagination
    paginator = Paginator(signals, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_form': search_form,
        'total_signals': signals.count(),
    }
    return render(request, 'signals/list.html', context)

def signal_detail(request, signal_id):
    signal = get_object_or_404(TradingSignal.objects.select_related('created_by').prefetch_related(
        'comments__user', 'comments__likes', 'likes'
    ), id=signal_id)
    
    # Increment view count
    signal.views += 1
    signal.save(update_fields=['views'])
    
    # Check if user liked this signal
    user_liked = False
    if request.user.is_authenticated:
        user_liked = request.user in signal.likes.all()
    
    # Comments
    comments = signal.comments.filter(parent=None).select_related('user').prefetch_related('likes')
    comment_form = SignalCommentForm()
    
    context = {
        'signal': signal,
        'user_liked': user_liked,
        'comments': comments,
        'comment_form': comment_form,
    }
    return render(request, 'signals/detail.html', context)

@login_required
def create_signal(request):
    if request.method == 'POST':
        form = TradingSignalForm(request.POST, request.FILES)
        if form.is_valid():
            signal = form.save(commit=False)
            signal.created_by = request.user
            signal.save()
            messages.success(request, 'Signal created successfully!')
            return redirect('signals:detail', signal_id=signal.id)
    else:
        form = TradingSignalForm()
    
    return render(request, 'signals/create.html', {'form': form})

@login_required
def edit_signal(request, signal_id):
    signal = get_object_or_404(TradingSignal, id=signal_id, created_by=request.user)
    
    if request.method == 'POST':
        form = TradingSignalForm(request.POST, request.FILES, instance=signal)
        if form.is_valid():
            form.save()
            messages.success(request, 'Signal updated successfully!')
            return redirect('signals:detail', signal_id=signal.id)
    else:
        form = TradingSignalForm(instance=signal)
    
    return render(request, 'signals/edit.html', {'form': form, 'signal': signal})

@login_required
def delete_signal(request, signal_id):
    signal = get_object_or_404(TradingSignal, id=signal_id, created_by=request.user)
    
    if request.method == 'POST':
        signal.delete()
        messages.success(request, 'Signal deleted successfully!')
        return redirect('signals:list')
    
    return render(request, 'signals/delete.html', {'signal': signal})

@login_required
@csrf_exempt
def like_signal(request, signal_id):
    if request.method == 'POST':
        signal = get_object_or_404(TradingSignal, id=signal_id)
        
        if request.user in signal.likes.all():
            signal.likes.remove(request.user)
            liked = False
        else:
            signal.likes.add(request.user)
            liked = True
        
        return JsonResponse({
            'success': True,
            'liked': liked,
            'total_likes': signal.total_likes
        })
    
    return JsonResponse({'success': False, 'error': 'Invalid method'})

@login_required
def add_comment(request, signal_id):
    signal = get_object_or_404(TradingSignal, id=signal_id)
    
    if request.method == 'POST':
        form = SignalCommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.signal = signal
            comment.user = request.user
            comment.save()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'comment': {
                        'id': comment.id,
                        'user': comment.user.username,
                        'content': comment.content,
                        'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M'),
                        'user_profile_url': comment.user.profile.profile_picture.url if comment.user.profile.profile_picture else None
                    }
                })
            
            messages.success(request, 'Comment added successfully!')
            return redirect('signals:detail', signal_id=signal.id)
    
    return redirect('signals:detail', signal_id=signal.id)

@login_required
def delete_comment(request, comment_id):
    comment = get_object_or_404(SignalComment, id=comment_id, user=request.user)
    
    if request.method == 'POST':
        signal_id = comment.signal.id
        comment.delete()
        messages.success(request, 'Comment deleted successfully!')
        return redirect('signals:detail', signal_id=signal_id)
    
    return render(request, 'signals/delete_comment.html', {'comment': comment})

@login_required
def my_signals(request):
    signals = TradingSignal.objects.filter(created_by=request.user).order_by('-created_at')
    
    paginator = Paginator(signals, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'is_my_signals': True,
    }
    return render(request, 'signals/my_signals.html', context)

@login_required
def create_alert(request):
    if request.method == 'POST':
        form = SignalAlertForm(request.POST)
        if form.is_valid():
            alert = form.save(commit=False)
            alert.user = request.user
            alert.save()
            messages.success(request, 'Alert created successfully!')
            return redirect('signals:alerts')
    else:
        form = SignalAlertForm()
    
    return render(request, 'signals/create_alert.html', {'form': form})

@login_required
def alerts_list(request):
    alerts = SignalAlert.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'signals/alerts.html', {'alerts': alerts})

@login_required
def delete_alert(request, alert_id):
    alert = get_object_or_404(SignalAlert, id=alert_id, user=request.user)
    
    if request.method == 'POST':
        alert.delete()
        messages.success(request, 'Alert deleted successfully!')
        return redirect('signals:alerts')
    
    return render(request, 'signals/delete_alert.html', {'alert': alert})

@login_required
@csrf_exempt
def update_signal_status(request, signal_id):
    if request.method == 'POST':
        signal = get_object_or_404(TradingSignal, id=signal_id, created_by=request.user)
        data = json.loads(request.body)
        
        new_status = data.get('status')
        hit_price = data.get('hit_price')
        
        if new_status in dict(TradingSignal.STATUS_CHOICES):
            signal.status = new_status
            
            # Update hit tracking
            if new_status == 'TP1_HIT' and hit_price:
                signal.tp1_hit_price = hit_price
                signal.tp1_hit_time = timezone.now()
            elif new_status == 'TP2_HIT' and hit_price:
                signal.tp2_hit_price = hit_price
                signal.tp2_hit_time = timezone.now()
            elif new_status == 'TP3_HIT' and hit_price:
                signal.tp3_hit_price = hit_price
                signal.tp3_hit_time = timezone.now()
            elif new_status == 'SL_HIT' and hit_price:
                signal.sl_hit_price = hit_price
                signal.sl_hit_time = timezone.now()
            
            signal.save()
            return JsonResponse({'success': True})
        
        return JsonResponse({'success': False, 'error': 'Invalid status'})
    
    return JsonResponse({'success': False, 'error': 'Invalid method'})

@csrf_exempt
def get_latest_signals(request):
    signals = TradingSignal.objects.filter(status='ACTIVE')[:10]
    data = []
    
    for signal in signals:
        data.append({
            'id': signal.id,
            'symbol': signal.symbol,
            'position_type': signal.position_type,
            'entry': float(signal.entry_min),
            'tp1': float(signal.tp1),
            'sl': float(signal.stop_loss),
            'created_at': signal.created_at.strftime('%H:%M'),
            'views': signal.views,
            'likes': signal.total_likes,
        })
    
    return JsonResponse({'success': True, 'signals': data})

@login_required
def like_comment(request, comment_id):
    """
    View to handle liking/unliking a comment
    """
    if request.method == 'POST':
        comment = get_object_or_404(SignalComment, id=comment_id)
        
        if request.user in comment.likes.all():
            comment.likes.remove(request.user)
            liked = False
        else:
            comment.likes.add(request.user)
            liked = True
            
        return JsonResponse({
            'success': True,
            'liked': liked,
            'total_likes': comment.total_likes
        })
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})


@login_required
def purchase_signal(request, signal_id):
    """Handle signal purchase"""
    # Get the signal without requiring is_premium=True
    signal = get_object_or_404(TradingSignal, id=signal_id)
    
    # Check if signal is premium
    if not signal.is_premium:
        messages.error(request, 'This signal is not for sale.')
        return redirect('signals:detail', signal_id=signal.id)
    
    # Check if signal has a price
    if signal.price <= 0:
        messages.error(request, 'This signal has no price set.')
        return redirect('signals:detail', signal_id=signal.id)
    
    # Check if user already has access
    if signal.purchased_by.filter(id=request.user.id).exists():
        messages.warning(request, 'You already have access to this signal!')
        return redirect('signals:detail', signal_id=signal.id)
    
    if request.method == 'POST':
        payment_method = request.POST.get('payment_method')
        
        # Process payment based on method
        if payment_method == 'BALANCE':
            # Check if user has sufficient balance
            if request.user.available_balance >= signal.price:
                # Deduct from balance
                request.user.available_balance -= signal.price
                request.user.save()
                
                # Calculate commissions
                admin_commission = signal.price
                creator_commission = 0
                
                # If signal has a creator (not admin), pay them commission
                if signal.created_by and signal.created_by.role == 'ANALYST':
                    creator_rate = signal.created_by.commission_rate / 100
                    creator_commission = signal.price * creator_rate
                    admin_commission = signal.price - creator_commission
                    
                    # Pay creator
                    signal.created_by.available_balance += creator_commission
                    signal.created_by.total_earnings += creator_commission
                    signal.created_by.save()
                
                # Create purchase record
                from .models import SignalPurchase
                purchase = SignalPurchase.objects.create(
                    user=request.user,
                    signal=signal,
                    amount_paid=signal.price,
                    payment_method='BALANCE',
                    transaction_id=f"PURCHASE_{request.user.id}_{signal.id}_{timezone.now().timestamp()}",
                    status='COMPLETED',
                    access_granted=True,
                    access_expiry=timezone.now() + timezone.timedelta(days=365),  # Lifetime access
                    admin_commission=admin_commission,
                    creator_commission=creator_commission
                )
                
                # Add user to purchased_by
                signal.purchased_by.add(request.user)
                
                # Create transaction record
                from payments.models import Transaction
                transaction = Transaction.objects.create(
                    user=request.user,
                    transaction_type='SIGNAL_PURCHASE',
                    amount=signal.price,
                    currency='USDT',
                    status='COMPLETED',
                    description=f"Purchase of signal: {signal.symbol}",
                    admin_commission=admin_commission,
                    creator_commission=creator_commission,
                    related_signal=signal
                )
                
                messages.success(request, f'Successfully purchased signal for ${signal.price}!')
                return redirect('signals:detail', signal_id=signal.id)
            else:
                messages.error(request, f'Insufficient balance. You need ${signal.price} but have ${request.user.available_balance}.')
                return redirect('payments:deposit')
        
        elif payment_method == 'MPESA':
            # Store purchase intent in session
            request.session['pending_purchase'] = {
                'signal_id': signal.id,
                'amount': float(signal.price),
                'type': 'signal'
            }
            # Redirect to M-Pesa payment
            return redirect('payments:mpesa_payment', amount=signal.price)
        
        elif payment_method == 'PAYPAL':
            # Store purchase intent in session
            request.session['pending_purchase'] = {
                'signal_id': signal.id,
                'amount': float(signal.price),
                'type': 'signal'
            }
            # Redirect to PayPal payment
            return redirect('payments:paypal_payment', amount=signal.price)
    
    # GET request - show purchase page
    context = {
        'signal': signal,
        'user_balance': request.user.available_balance
    }
    return render(request, 'signals/purchase.html', context)

@login_required
def tip_signal(request, signal_id):
    """Handle tipping on a signal"""
    signal = get_object_or_404(TradingSignal, id=signal_id)
    
    if request.method == 'POST':
        amount = request.POST.get('amount')
        message = request.POST.get('message', '')
        
        try:
            amount = float(amount)
            if amount <= 0:
                messages.error(request, 'Amount must be greater than 0.')
                return redirect('signals:detail', signal_id=signal.id)
        except (TypeError, ValueError):
            messages.error(request, 'Invalid amount.')
            return redirect('signals:detail', signal_id=signal.id)
        
        # Check if user has enough balance
        if request.user.available_balance < amount:
            messages.error(request, f'Insufficient balance. You have ${request.user.available_balance}.')
            return redirect('signals:detail', signal_id=signal.id)
        
        # Process tip
        request.user.available_balance -= amount
        request.user.save()
        
        # Add to signal's tips total
        signal.tips_total += amount
        signal.save()
        
        # Pay signal creator
        if signal.created_by:
            signal.created_by.available_balance += amount
            signal.created_by.total_earnings += amount
            signal.created_by.save()
        
        # Create tip record
        from .models import SignalTip
        SignalTip.objects.create(
            signal=signal,
            sender=request.user,
            receiver=signal.created_by,
            amount=amount,
            message=message
        )
        
        # Create transaction
        Transaction.objects.create(
            user=request.user,
            transaction_type='TIP_SENT',
            amount=amount,
            currency='USDT',
            status='COMPLETED',
            description=f"Tip for signal: {signal.symbol}",
            related_signal=signal
        )
        
        messages.success(request, f'Successfully tipped ${amount} to signal creator!')
        return redirect('signals:detail', signal_id=signal.id)
    
    return redirect('signals:detail', signal_id=signal.id)

