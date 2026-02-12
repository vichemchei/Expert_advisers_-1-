import MetaTrader5 as mt5
import pandas as pd
import time
from datetime import datetime


# --------- Initialize MT5 ---------
# If you get IPC timeout, give the full path to terminal64.exe
MT5_PATH = r"C:\Program Files\MetaTrader 5\terminal64.exe"

if not mt5.initialize(path=MT5_PATH):
    print("MT5 initialization failed:", mt5.last_error())
    quit()


# --------- Parameters ---------
symbols = ["XAUUSD", "GBPUSD", "GBPJPY", "EURUSD", "AUDUSD", "USDJPY"]
lot_size = 0.01
risk_per_trade = 0.20  # 20%
stop_loss_pips = 100
take_profit_pips = 150
rsi_period = 14
ema_period = 200  # Changed from MA to EMA
stoch_k_period = 14
stoch_d_period = 3
stoch_slowing = 3


# --------- Helper Functions ---------
def is_news_time():
    # Placeholder - integrate news filter later
    return False


def calculate_rsi(prices, period=14):
    """Calculate RSI properly using price differences."""
    series = pd.Series(prices)
    delta = series.diff()

    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi.iloc[-1]  # latest RSI value


def calculate_ema(prices, period):
    """Calculate Exponential Moving Average."""
    series = pd.Series(prices)
    ema = series.ewm(span=period, adjust=False).mean()
    return ema.iloc[-1]  # latest EMA value


def calculate_stochastic(highs, lows, closes, k_period=14, d_period=3, slowing=3):
    """Calculate Stochastic Oscillator %K and %D."""
    high_series = pd.Series(highs)
    low_series = pd.Series(lows)
    close_series = pd.Series(closes)
    
    # Calculate %K
    lowest_low = low_series.rolling(window=k_period).min()
    highest_high = high_series.rolling(window=k_period).max()
    
    k_percent = 100 * ((close_series - lowest_low) / (highest_high - lowest_low))
    
    # Apply slowing to %K
    k_percent_slowed = k_percent.rolling(window=slowing).mean()
    
    # Calculate %D (moving average of slowed %K)
    d_percent = k_percent_slowed.rolling(window=d_period).mean()
    
    return k_percent_slowed.iloc[-1], d_percent.iloc[-1]


def get_signal(symbol):
    """
    Enhanced signal generation using RSI, EMA, and Stochastic Oscillator.
    
    Buy Signal: Stochastic %K is in oversold area (<20) AND RSI > 50
    Sell Signal: Stochastic %K is in overbought area (>80) AND RSI < 50
    Price must also be above/below EMA200 for additional confirmation
    """
    # Get more data to accommodate EMA200 calculation - using 5-minute timeframe
    data_needed = max(ema_period, stoch_k_period, rsi_period) + 50
    rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M5, 0, data_needed)
    
    if rates is None or len(rates) < data_needed:
        print(f"Not enough data for {symbol} - need {data_needed}, got {len(rates) if rates else 0}")
        return None

    # Extract OHLC data
    highs = [x['high'] for x in rates]
    lows = [x['low'] for x in rates]
    closes = [x['close'] for x in rates]
    
    # Calculate indicators
    rsi = calculate_rsi(closes, rsi_period)
    ema200 = calculate_ema(closes, ema_period)
    stoch_k, stoch_d = calculate_stochastic(highs, lows, closes, stoch_k_period, stoch_d_period, stoch_slowing)
    
    last_price = closes[-1]
    
    # Debug print (optional - remove in production)
    print(f"{symbol}: RSI={rsi:.2f}, EMA200={ema200:.5f}, Price={last_price:.5f}, Stoch %K={stoch_k:.2f}, %D={stoch_d:.2f}")
    
    # Buy Signal Logic
    # Stochastic oversold (<20) + RSI > 50 + Price above EMA200
    if stoch_k < 20 and rsi > 50 and last_price > ema200:
        print(f"BUY signal for {symbol}: Stochastic oversold ({stoch_k:.2f}), RSI bullish ({rsi:.2f}), Price above EMA200")
        return "buy"
    
    # Sell Signal Logic  
    # Stochastic overbought (>70) + RSI < 50 + Price below EMA200
    elif stoch_k > 70 and rsi < 50 and last_price < ema200:
        print(f"SELL signal for {symbol}: Stochastic overbought ({stoch_k:.2f}), RSI bearish ({rsi:.2f}), Price below EMA200")
        return "sell"

    return None


def calculate_lot(symbol, sl_pips):
    acc_info = mt5.account_info()
    if acc_info is None:
        return lot_size
    balance = acc_info.balance
    risk_amount = balance * risk_per_trade
    pip_value = 10  # Approximate placeholder
    lot = round((risk_amount / (sl_pips * pip_value)) * 0.1, 2)
    return max(lot, 0.01)


def get_filling_mode(symbol):
    """Get the appropriate filling mode for the symbol."""
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info is None:
        return mt5.ORDER_FILLING_FOK
    
    # Check what filling modes are supported
    filling_modes = symbol_info.filling_mode
    
    if filling_modes & 2:  # ORDER_FILLING_IOC
        return mt5.ORDER_FILLING_IOC
    elif filling_modes & 1:  # ORDER_FILLING_FOK
        return mt5.ORDER_FILLING_FOK
    else:
        return mt5.ORDER_FILLING_RETURN


def open_trade(symbol, action):
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info is None or not mt5.symbol_select(symbol, True):
        print(f"Symbol {symbol} not available")
        return

    tick = mt5.symbol_info_tick(symbol)
    if tick is None:
        print(f"No tick for {symbol}")
        return

    point = symbol_info.point
    price = tick.ask if action == "buy" else tick.bid

    sl = price - stop_loss_pips * point if action == "buy" else price + stop_loss_pips * point
    tp = price + take_profit_pips * point if action == "buy" else price - take_profit_pips * point
    lot = calculate_lot(symbol, stop_loss_pips)

    # Get the appropriate filling mode for this symbol
    filling_mode = get_filling_mode(symbol)

    # Re-fetch tick immediately before sending
    tick = mt5.symbol_info_tick(symbol)
    price = tick.ask if action == "buy" else tick.bid

    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbol,
        "volume": lot,
        "type": mt5.ORDER_TYPE_BUY if action == "buy" else mt5.ORDER_TYPE_SELL,
        "price": price,
        "sl": sl,
        "tp": tp,
        "deviation": 50,   # allow 5 pips / 50 points deviation
        "magic": 100234,
        "comment": "RSI-Stoch-EMA-Bot-5M",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": filling_mode,  # Use dynamic filling mode
    }

    result = mt5.order_send(request)
    if result.retcode != mt5.TRADE_RETCODE_DONE:
        print(f"{symbol} {action} failed: {result.retcode}, {result.comment}")
        # Try alternative filling modes if the first one fails
        if result.retcode == 10030:  # Unsupported filling mode
            for alt_filling in [mt5.ORDER_FILLING_FOK, mt5.ORDER_FILLING_IOC]:
                if alt_filling != filling_mode:
                    request["type_filling"] = alt_filling
                    result = mt5.order_send(request)
                    if result.retcode == mt5.TRADE_RETCODE_DONE:
                        print(f"{symbol} {action} trade opened at {price} with {alt_filling}")
                        return
                    else:
                        print(f"Alternative filling mode {alt_filling} also failed: {result.retcode}")
        print(f"All filling modes failed for {symbol}")
    else:
        print(f"{symbol} {action} trade opened at {price}")


# --------- Main Loop ---------
print("Starting Enhanced RSI-Stochastic-EMA Trading Bot (5-Minute Timeframe)...")
print("Signal Logic:")
print("- BUY: Stochastic %K < 20 (oversold) + RSI > 50 + Price > EMA200")
print("- SELL: Stochastic %K > 80 (overbought) + RSI < 50 + Price < EMA200")
print("- Timeframe: 5 minutes")
print()

print("Checking supported filling modes for symbols...")

# Check filling modes for all symbols at startup
for symbol in symbols:
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info:
        filling_mode = get_filling_mode(symbol)
        print(f"{symbol}: Using filling mode {filling_mode}")

print("\nStarting trading loop...")

while True:
    if not is_news_time():
        print(f"\n--- Checking signals at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---")
        for symbol in symbols:
            signal = get_signal(symbol)
            if signal:
                print(f"🔥 TRADING SIGNAL: {symbol} - {signal.upper()}")
                open_trade(symbol, signal)
            else:
                print(f"No signal for {symbol}")
    
    print(f"Sleeping for 5 minutes... Next check at {datetime.fromtimestamp(time.time() + 300).strftime('%Y-%m-%d %H:%M:%S')}")
    time.sleep(300)  # Check every 5 minutes