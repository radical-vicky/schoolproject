# This file is intentionally left empty
# API app uses models from other apps (accounts, signals, trading, payments)
# Do not define any models here to avoid conflicts

# Import models for reference (optional)
from accounts.models import User, UserProfile
from signals.models import TradingSignal, SignalComment
from trading.models import UserTrade, Watchlist
from social.models import Post, Comment
from payments.models import Transaction, DepositRequest, WithdrawalRequest, PaymentMethod

# This file exists only to make the directory a Python package
# All models are imported from their respective apps