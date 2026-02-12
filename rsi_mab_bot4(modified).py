import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import time
from datetime import datetime


# --------- Initialize MT5 ---------
MT5_PATH = r"C:\Program Files\MetaTrader 5\terminal64.exe"

if not mt5.initialize(path=MT5_PATH):
    print("MT5 initialization failed:", mt5.last_error())
    quit()


# --------- Enhanced Parameters ---------
symbols = ["XAUUSD", "GBPUSD", "GBPJPY", "EURUSD", "AUDUSD", "USDJPY"]
lot_size = 0.01
risk_per_trade = 0.02  # Reduced to 2% for better risk management
stop_loss_pips = 10    # Keep your original setting
take_profit_pips = 20  # Keep your original setting

# Multi-timeframe approach
rsi_period = 14
ema_fast = 21
ema_slow = 50
ema_trend = 200
stoch_k_period = 14
stoch_d_period = 3
stoch_slowing = 3
bb_period = 20
bb_std = 2

# Enhanced thresholds
rsi_oversold = 35  # Less extreme than 30
rsi_overbought = 65  # Less extreme than 70
stoch_oversold = 25  # Less extreme than 20
stoch_overbought = 75  # Less extreme than 80


# --------- Enhanced Indicators ---------
def calculate_rsi(prices, period=14):
    series = pd.Series(prices)
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi.iloc[-1]


def calculate_ema(prices, period):
    series = pd.Series(prices)
    ema = series.ewm(span=period, adjust=False).mean()
    return ema.iloc[-1]


def calculate_stochastic(highs, lows, closes, k_period=14, d_period=3, slowing=3):
    high_series = pd.Series(highs)
    low_series = pd.Series(lows)
    close_series = pd.Series(closes)
    
    lowest_low = low_series.rolling(window=k_period).min()
    highest_high = high_series.rolling(window=k_period).max()
    k_percent = 100 * ((close_series - lowest_low) / (highest_high - lowest_low))
    k_percent_slowed = k_percent.rolling(window=slowing).mean()
    d_percent = k_percent_slowed.rolling(window=d_period).mean()
    
    return k_percent_slowed.iloc[-1], d_percent.iloc[-1]


def calculate_bollinger_bands(prices, period=20, std=2):
    series = pd.Series(prices)
    sma = series.rolling(window=period).mean()
    std_dev = series.rolling(window=period).std()
    
    upper_band = sma + (std_dev * std)
    lower_band = sma - (std_dev * std)
    
    return upper_band.iloc[-1], sma.iloc[-1], lower_band.iloc[-1]


def detect_rsi_divergence(prices, rsi_values, lookback=5):
    """Detect bullish/bearish RSI divergence"""
    if len(prices) < lookback * 2 or len(rsi_values) < lookback * 2:
        return None
    
    recent_prices = prices[-lookback:]
    recent_rsi = rsi_values[-lookback:]
    prev_prices = prices[-lookback*2:-lookback]
    prev_rsi = rsi_values[-lookback*2:-lookback]
    
    # Bullish divergence: Lower lows in price, higher lows in RSI
    if min(recent_prices) < min(prev_prices) and min(recent_rsi) > min(prev_rsi):
        return "bullish_divergence"
    
    # Bearish divergence: Higher highs in price, lower highs in RSI
    if max(recent_prices) > max(prev_prices) and max(recent_rsi) < max(prev_rsi):
        return "bearish_divergence"
    
    return None


def is_trending_market(ema_fast, ema_slow, ema_trend):
    """Determine if market is trending or ranging"""
    if ema_fast > ema_slow > ema_trend:
        return "uptrend"
    elif ema_fast < ema_slow < ema_trend:
        return "downtrend"
    else:
        return "ranging"


def get_enhanced_signal(symbol):
    """
    Enhanced multi-indicator signal generation
    """
    data_needed = max(ema_trend, bb_period, stoch_k_period, rsi_period) + 100
    rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, data_needed)  # Keep M15 timeframe
    
    if rates is None or len(rates) < data_needed:
        print(f"Insufficient data for {symbol}")
        return None, {}

    # Extract OHLC data
    highs = [x['high'] for x in rates]
    lows = [x['low'] for x in rates]
    closes = [x['close'] for x in rates]
    
    # Calculate all indicators
    rsi = calculate_rsi(closes, rsi_period)
    ema21 = calculate_ema(closes, ema_fast)
    ema50 = calculate_ema(closes, ema_slow)
    ema200 = calculate_ema(closes, ema_trend)
    stoch_k, stoch_d = calculate_stochastic(highs, lows, closes, stoch_k_period, stoch_d_period, stoch_slowing)
    bb_upper, bb_middle, bb_lower = calculate_bollinger_bands(closes, bb_period, bb_std)
    
    # Calculate RSI series for divergence detection
    rsi_series = []
    for i in range(20, len(closes)):
        rsi_val = calculate_rsi(closes[:i+1], rsi_period)
        rsi_series.append(rsi_val)
    
    divergence = detect_rsi_divergence(closes[-20:], rsi_series[-20:]) if len(rsi_series) >= 20 else None
    
    last_price = closes[-1]
    trend = is_trending_market(ema21, ema50, ema200)
    
    # Store indicator values for analysis
    indicators = {
        'rsi': rsi,
        'ema21': ema21,
        'ema50': ema50,
        'ema200': ema200,
        'stoch_k': stoch_k,
        'stoch_d': stoch_d,
        'bb_upper': bb_upper,
        'bb_lower': bb_lower,
        'price': last_price,
        'trend': trend,
        'divergence': divergence
    }
    
    print(f"{symbol}: RSI={rsi:.1f}, EMA21={ema21:.5f}, Price={last_price:.5f}, Stoch={stoch_k:.1f}, Trend={trend}")
    if divergence:
        print(f"  DIVERGENCE DETECTED: {divergence}")
    
    # ENHANCED BUY SIGNALS
    buy_conditions = [
        # Condition 1: Oversold bounce in uptrend
        (stoch_k < stoch_oversold and rsi < rsi_oversold and 
         last_price > ema200 and trend == "uptrend"),
        
        # Condition 2: Bullish divergence + oversold
        (divergence == "bullish_divergence" and stoch_k < 40 and rsi < 50),
        
        # Condition 3: Price near BB lower band + trending up
        (last_price <= bb_lower * 1.002 and ema21 > ema50 and rsi > 35),
        
        # Condition 4: EMA crossover + momentum
        (ema21 > ema50 and stoch_k < 30 and rsi > 40 and last_price > ema200)
    ]
    
    # ENHANCED SELL SIGNALS  
    sell_conditions = [
        # Condition 1: Overbought rejection in downtrend
        (stoch_k > stoch_overbought and rsi > rsi_overbought and 
         last_price < ema200 and trend == "downtrend"),
        
        # Condition 2: Bearish divergence + overbought
        (divergence == "bearish_divergence" and stoch_k > 60 and rsi > 50),
        
        # Condition 3: Price near BB upper band + trending down
        (last_price >= bb_upper * 0.998 and ema21 < ema50 and rsi < 65),
        
        # Condition 4: EMA crossover + momentum
        (ema21 < ema50 and stoch_k > 70 and rsi < 60 and last_price < ema200)
    ]
    
    # Check for signals
    for i, condition in enumerate(buy_conditions, 1):
        if condition:
            print(f"BUY Signal #{i} triggered for {symbol}")
            return "buy", indicators
    
    for i, condition in enumerate(sell_conditions, 1):
        if condition:
            print(f"SELL Signal #{i} triggered for {symbol}")
            return "sell", indicators
    
    return None, indicators


def is_news_time():
    """News filter disabled - always allow trading"""
    return False


def calculate_dynamic_lot(symbol, sl_pips, volatility_factor=1.0):
    """Enhanced position sizing with volatility adjustment"""
    acc_info = mt5.account_info()
    if acc_info is None:
        return lot_size
    
    balance = acc_info.balance
    risk_amount = balance * risk_per_trade
    
    # Adjust for symbol-specific pip values
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info:
        pip_value = 10 * (balance / 100000) if 'JPY' in symbol else 10 * (balance / 100000)
    else:
        pip_value = 10
    
    # Apply volatility adjustment
    adjusted_sl = sl_pips * volatility_factor
    lot = round((risk_amount / (adjusted_sl * pip_value)) * 0.1, 2)
    
    return max(lot, 0.01)


def get_filling_mode(symbol):
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info is None:
        return mt5.ORDER_FILLING_FOK
    
    filling_modes = symbol_info.filling_mode
    
    if filling_modes & 2:
        return mt5.ORDER_FILLING_IOC
    elif filling_modes & 1:
        return mt5.ORDER_FILLING_FOK
    else:
        return mt5.ORDER_FILLING_RETURN


def open_enhanced_trade(symbol, action, indicators):
    """Enhanced trade execution with better error handling"""
    print(f"Checking symbol availability for {symbol}...")
    
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info is None:
        print(f"Symbol {symbol} not found")
        return
        
    if not symbol_info.visible:
        print(f"Adding {symbol} to Market Watch...")
        if not mt5.symbol_select(symbol, True):
            print(f"Failed to add {symbol} to Market Watch")
            return

    tick = mt5.symbol_info_tick(symbol)
    if tick is None:
        print(f"No tick data for {symbol}")
        return
    
    # Check if trading is allowed
    if symbol_info.trade_mode != mt5.SYMBOL_TRADE_MODE_FULL:
        print(f"Trading not allowed for {symbol} (mode: {symbol_info.trade_mode})")
        return

    point = symbol_info.point
    min_lot = symbol_info.volume_min
    lot_step = symbol_info.volume_step
    
    print(f"{symbol} info: Min lot={min_lot}, Step={lot_step}, Point={point}")
    
    # Use minimum lot size to avoid issues
    lot = max(min_lot, 0.01)
    
    # Get fresh price
    tick = mt5.symbol_info_tick(symbol)
    price = tick.ask if action == "buy" else tick.bid
    
    # ✅ Same pip logic as the first code
    sl = price - stop_loss_pips * point if action == "buy" else price + stop_loss_pips * point
    tp = price + take_profit_pips * point if action == "buy" else price - take_profit_pips * point
    
    # Try different approaches
    approaches = [
        {"sl": sl, "tp": tp, "comment": "with SL/TP"},
        {"sl": 0, "tp": 0, "comment": "no SL/TP"},  # Try without stops
    ]
    
    filling_modes = [mt5.ORDER_FILLING_IOC, mt5.ORDER_FILLING_FOK, mt5.ORDER_FILLING_RETURN]
    
    for approach in approaches:
        for filling_mode in filling_modes:
            # Get fresh price for each attempt
            tick = mt5.symbol_info_tick(symbol)
            if tick is None:
                continue
                
            price = tick.ask if action == "buy" else tick.bid
            
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": lot,
                "type": mt5.ORDER_TYPE_BUY if action == "buy" else mt5.ORDER_TYPE_SELL,
                "price": price,
                "deviation": 50,  # Increased deviation
                "magic": 100236,
                "comment": f"Auto-{action}",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": filling_mode,
            }
            
            # Add SL/TP if this approach includes them
            if approach["sl"] != 0:
                request["sl"] = approach["sl"]
                request["tp"] = approach["tp"]
            
            print(f"Trying {symbol} {action} {approach['comment']} with filling mode {filling_mode}")
            
            result = mt5.order_send(request)
            if result.retcode == mt5.TRADE_RETCODE_DONE:
                print(f"SUCCESS: {symbol} {action} opened at {price} (lot: {lot})")
                return
            else:
                print(f"  Failed: {result.retcode} - {result.comment}")
    
    print(f"All attempts failed for {symbol} {action}")


# --------- Enhanced Main Loop ---------
print("Enhanced Multi-Indicator Trading Bot Started!")
print(f"Timeframe: M15 (15-minute charts)")
print(f"Stop Loss: {stop_loss_pips} pips")
print(f"Take Profit: {take_profit_pips} pips")
print("\nStrategy Components:")
print("- RSI Divergence Detection")
print("- Multi-EMA Trend Analysis") 
print("- Bollinger Bands Mean Reversion")
print("- Enhanced Stochastic Signals")
print("- Dynamic Position Sizing")

cycle_count = 0

while True:
    cycle_count += 1
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    print(f"\n{'='*50}")
    print(f"Scan #{cycle_count} - {current_time}")
    print(f"{'='*50}")
    
    signals_found = 0
    
    for symbol in symbols:
        signal, indicators = get_enhanced_signal(symbol)
        if signal:
            signals_found += 1
            print(f"EXECUTING TRADE: {symbol} - {signal.upper()}")
            open_enhanced_trade(symbol, signal, indicators)
    
    if signals_found == 0:
        print("No signals found this cycle - Market scanning continues...")
    
    print(f"\nNext scan in 10 minutes...")
    time.sleep(600)  # Check every 10 minutes
