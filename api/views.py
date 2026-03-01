from rest_framework import viewsets, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from signals.models import TradingSignal
from social.models import Post
from trading.models import UserTrade
from payments.models import Transaction, DepositRequest
from .serializers import (
    UserSerializer, TradingSignalSerializer, PostSerializer,
    UserTradeSerializer, TransactionSerializer
)
import ccxt
import requests
import json
from decimal import Decimal
from django.conf import settings
from datetime import datetime
import base64

User = get_user_model()

class TradingSignalViewSet(viewsets.ModelViewSet):
    queryset = TradingSignal.objects.all().order_by('-created_at')
    serializer_class = TradingSignalSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

class PostViewSet(viewsets.ModelViewSet):
    queryset = Post.objects.filter(is_published=True).order_by('-created_at')
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class UserTradeViewSet(viewsets.ModelViewSet):
    serializer_class = UserTradeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserTrade.objects.filter(user=self.request.user)

class TransactionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Transaction.objects.filter(user=self.request.user)

@api_view(['GET'])
def get_market_prices(request):
    """Get prices for multiple symbols"""
    symbols = request.GET.getlist('symbols', ['BTCUSDT', 'ETHUSDT', 'BNBUSDT'])
    exchange = ccxt.binance()
    prices = {}
    
    for symbol in symbols:
        try:
            ticker = exchange.fetch_ticker(symbol)
            prices[symbol] = {
                'price': ticker['last'],
                'change': ticker['percentage'],
                'high': ticker['high'],
                'low': ticker['low'],
                'volume': ticker['quoteVolume']
            }
        except:
            prices[symbol] = {'error': 'Unable to fetch price'}
    
    return Response(prices)

@api_view(['GET'])
def get_price(request, symbol):
    """Get current price for a symbol"""
    try:
        exchange = ccxt.binance()
        ticker = exchange.fetch_ticker(symbol)
        return Response({
            'success': True,
            'symbol': symbol,
            'price': ticker['last'],
            'change': ticker['percentage'],
            'high': ticker['high'],
            'low': ticker['low'],
            'volume': ticker['quoteVolume']
        })
    except Exception as e:
        return Response({'success': False, 'error': str(e)})

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def get_user_balance(request):
    """Get user's balance"""
    user = request.user
    return Response({
        'available_balance': float(user.available_balance),
        'total_earnings': float(user.total_earnings)
    })

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def get_user_stats(request):
    """Get user's trading statistics"""
    user = request.user
    trades = UserTrade.objects.filter(user=user)
    
    total_trades = trades.count()
    winning_trades = trades.filter(pnl__gt=0).count()
    total_pnl = sum(trade.pnl for trade in trades if trade.pnl) or 0
    
    return Response({
        'total_trades': total_trades,
        'winning_trades': winning_trades,
        'win_rate': (winning_trades / total_trades * 100) if total_trades > 0 else 0,
        'total_pnl': float(total_pnl)
    })

# M-Pesa Payment Views
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def mpesa_stk_push(request):
    """Initiate M-Pesa STK Push"""
    phone = request.data.get('phone')
    amount = request.data.get('amount')
    
    # M-Pesa API credentials (set these in settings.py)
    consumer_key = getattr(settings, 'MPESA_CONSUMER_KEY', '')
    consumer_secret = getattr(settings, 'MPESA_CONSUMER_SECRET', '')
    business_shortcode = getattr(settings, 'MPESA_BUSINESS_SHORTCODE', '')
    passkey = getattr(settings, 'MPESA_PASSKEY', '')
    
    # Get access token
    api_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    response = requests.get(api_url, auth=(consumer_key, consumer_secret))
    access_token = response.json()['access_token']
    
    # STK Push request
    stk_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
    headers = { "Authorization": f"Bearer {access_token}" }
    
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    password = base64.b64encode(
        (business_shortcode + passkey + timestamp).encode()
    ).decode()
    
    payload = {
        "BusinessShortCode": business_shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": amount,
        "PartyA": phone,
        "PartyB": business_shortcode,
        "PhoneNumber": phone,
        "CallBackURL": "https://your-domain.com/api/payments/mpesa/callback/",
        "AccountReference": "CryptoSignalPro",
        "TransactionDesc": "Deposit"
    }
    
    response = requests.post(stk_url, json=payload, headers=headers)
    
    if response.status_code == 200:
        # Create deposit request
        deposit = DepositRequest.objects.create(
            user=request.user,
            amount=amount,
            currency='KES',
            method='MPESA',
            mpesa_phone=phone,
            status='PENDING'
        )
        return Response({
            'success': True,
            'message': 'STK Push sent. Check your phone to complete payment.',
            'checkout_request_id': response.json().get('CheckoutRequestID')
        })
    
    return Response({'success': False, 'error': 'Failed to initiate payment'})

@api_view(['POST'])
def mpesa_callback(request):
    """M-Pesa callback URL"""
    data = request.data
    
    # Extract payment details
    if data.get('Body'):
        stk_callback = data['Body']['stkCallback']
        result_code = stk_callback['ResultCode']
        checkout_id = stk_callback['CheckoutRequestID']
        
        if result_code == 0:
            # Payment successful
            amount = stk_callback['CallbackMetadata']['Item'][0]['Value']
            mpesa_receipt = stk_callback['CallbackMetadata']['Item'][1]['Value']
            phone = stk_callback['CallbackMetadata']['Item'][4]['Value']
            
            # Find and update deposit request
            deposit = DepositRequest.objects.filter(
                mpesa_reference=checkout_id
            ).first()
            
            if deposit:
                deposit.status = 'COMPLETED'
                deposit.save()
                
                # Create transaction
                Transaction.objects.create(
                    user=deposit.user,
                    transaction_type='DEPOSIT',
                    amount=deposit.amount,
                    currency='KES',
                    status='COMPLETED',
                    payment_method='MPESA',
                    payment_reference=mpesa_receipt
                )
                
                # Update user balance
                deposit.user.available_balance += deposit.amount
                deposit.user.save()
    
    return Response({"ResultCode": 0, "ResultDesc": "Success"})

# PayPal Payment Views
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def create_paypal_payment(request):
    """Create PayPal payment"""
    import paypalrestsdk
    
    amount = request.data.get('amount')
    
    # Configure PayPal (set these in settings.py)
    paypalrestsdk.configure({
        "mode": getattr(settings, 'PAYPAL_MODE', 'sandbox'),  # sandbox or live
        "client_id": getattr(settings, 'PAYPAL_CLIENT_ID', ''),
        "client_secret": getattr(settings, 'PAYPAL_CLIENT_SECRET', '')
    })
    
    payment = paypalrestsdk.Payment({
        "intent": "sale",
        "payer": {
            "payment_method": "paypal"
        },
        "redirect_urls": {
            "return_url": "http://localhost:8000/api/payments/paypal/execute/",
            "cancel_url": "http://localhost:8000/payments/cancel/"
        },
        "transactions": [{
            "item_list": {
                "items": [{
                    "name": "Account Deposit",
                    "sku": "deposit",
                    "price": str(amount),
                    "currency": "USD",
                    "quantity": 1
                }]
            },
            "amount": {
                "total": str(amount),
                "currency": "USD"
            },
            "description": f"Deposit ${amount} to CryptoSignal Pro account"
        }]
    })
    
    if payment.create():
        # Create deposit request
        deposit = DepositRequest.objects.create(
            user=request.user,
            amount=amount,
            currency='USD',
            method='PAYPAL',
            status='PENDING'
        )
        
        # Find approval URL
        approval_url = next(link.href for link in payment.links if link.rel == "approval_url")
        
        return Response({
            'success': True,
            'payment_id': payment.id,
            'approval_url': approval_url
        })
    
    return Response({'success': False, 'error': payment.error})

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def execute_paypal_payment(request):
    """Execute PayPal payment after approval"""
    import paypalrestsdk
    
    payment_id = request.GET.get('paymentId')
    payer_id = request.GET.get('PayerID')
    
    payment = paypalrestsdk.Payment.find(payment_id)
    
    if payment.execute({"payer_id": payer_id}):
        # Find deposit request
        deposit = DepositRequest.objects.filter(
            user=request.user,
            status='PENDING',
            method='PAYPAL'
        ).latest('created_at')
        
        deposit.status = 'COMPLETED'
        deposit.save()
        
        # Create transaction
        Transaction.objects.create(
            user=request.user,
            transaction_type='DEPOSIT',
            amount=deposit.amount,
            currency='USD',
            status='COMPLETED',
            payment_method='PAYPAL',
            payment_reference=payment_id
        )
        
        # Update user balance
        request.user.available_balance += deposit.amount
        request.user.save()
        
        return Response({'success': True, 'message': 'Payment completed successfully'})
    
    return Response({'success': False, 'error': payment.error})

# Crypto Payment Views
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def create_crypto_payment(request):
    """Create cryptocurrency payment address"""
    import qrcode
    import io
    import base64
    
    amount = request.data.get('amount')
    currency = request.data.get('currency', 'USDT')
    
    # Generate unique payment address (you'll need to integrate with a crypto payment processor)
    # This is a simplified example
    payment_address = "0x742d35Cc6634C0532925a3b844Bc454e4438f44e"
    
    # Generate QR code
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(f"{currency}:{payment_address}?amount={amount}")
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    # Create deposit request
    deposit = DepositRequest.objects.create(
        user=request.user,
        amount=amount,
        currency=currency,
        method='CRYPTO',
        crypto_address=payment_address,
        status='PENDING'
    )
    
    return Response({
        'success': True,
        'address': payment_address,
        'amount': amount,
        'currency': currency,
        'qr_code': f"data:image/png;base64,{qr_base64}",
        'deposit_id': deposit.id
    })

@api_view(['POST'])
def verify_crypto_payment(request):
    """Verify cryptocurrency payment"""
    deposit_id = request.data.get('deposit_id')
    tx_hash = request.data.get('tx_hash')
    
    # Verify transaction on blockchain (simplified)
    # In production, you'd verify the transaction on the appropriate blockchain
    
    deposit = DepositRequest.objects.get(id=deposit_id)
    
    # Mock verification - in production, actually verify the transaction
    deposit.status = 'COMPLETED'
    deposit.crypto_txid = tx_hash
    deposit.save()
    
    # Create transaction
    Transaction.objects.create(
        user=deposit.user,
        transaction_type='DEPOSIT',
        amount=deposit.amount,
        currency=deposit.currency,
        status='COMPLETED',
        payment_method='CRYPTO',
        crypto_txid=tx_hash
    )
    
    # Update user balance
    deposit.user.available_balance += deposit.amount
    deposit.user.save()
    
    return Response({'success': True, 'message': 'Payment verified successfully'})