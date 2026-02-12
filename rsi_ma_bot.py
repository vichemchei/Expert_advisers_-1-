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
symbols = ["XAUUSD", "GBPUSD", "GBPJPY", "EURUSD", "AUDUSD", "USDJPY","USDCNH","AUDCAD","AUDNZD","AUDJPY","AUDSDG"]
lot_size = 0.01
risk_per_trade = 0.20 # 20%
stop_loss_pips = 100
take_profit_pips = 150
rsi_period = 14
ma_period = 50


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


def get_signal(symbol):
    rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, ma_period + rsi_period + 1)
    if rates is None or len(rates) < ma_period + rsi_period:
        print(f"Not enough data for {symbol}")
        return None

    closes = [x['close'] for x in rates]
    rsi = calculate_rsi(closes, rsi_period)
    ma = pd.Series(closes).rolling(ma_period).mean().iloc[-1]
    last_price = closes[-1]

    if rsi > 50 and last_price > ma:
        return "buy"
    elif rsi < 50 and last_price < ma:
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
        "comment": "RSI-MA-Bot",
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
print("Starting RSI-MA Trading Bot...")
print("Bot will check for signals every 10 minutes...")
print("Checking supported filling modes for symbols...")

# Check filling modes for all symbols at startup
for symbol in symbols:
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info:
        filling_mode = get_filling_mode(symbol)
        print(f"{symbol}: Using filling mode {filling_mode}")

while True:
    if not is_news_time():
        for symbol in symbols:
            signal = get_signal(symbol)
            if signal:
                print(f"Signal detected: {symbol} - {signal}")
                open_trade(symbol, signal)
    time.sleep(600)  # Check every 10 minutes (600 seconds)