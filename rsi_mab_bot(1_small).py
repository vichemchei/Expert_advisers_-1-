import MetaTrader5 as mt5
import pandas as pd
import time
from datetime import datetime
import pytz


# --------- Initialize MT5 ---------
# If you get IPC timeout, give the full path to terminal64.exe
MT5_PATH = r"C:\Program Files\MetaTrader 5\terminal64.exe"

if not mt5.initialize(path=MT5_PATH):
    print("MT5 initialization failed:", mt5.last_error())
    quit()


# --------- Parameters ---------
symbols = ["XAUUSD", "GBPUSD", "AUDUSD", "USDJPY","AUDJPY","NZDUSD","AUDCAD"]
lot_size = 0.01
risk_per_trade = 0.20 # 20%
stop_loss_pips = 100
take_profit_pips = 150
rsi_period = 14
ma_period = 50

# Trailing Stop Parameters
TRAILING_STOP_ENABLED = True
TRAILING_START_PIPS = 50  # Start trailing after 50 pips profit
TRAILING_STOP_DISTANCE_PIPS = 30  # Trail 30 pips behind the best price

# Trading time parameters (EAT - East Africa Time)
# Define specific trading windows: (start_hour, start_min, end_hour, end_min)
TRADING_WINDOWS = [
    (4, 0, 5, 0),      # 4:00 AM - 5:00 AM
    (10, 0, 11, 0),    # 10:00 AM - 11:00 AM
    (14, 30, 16, 0),   # 2:30 PM - 4:00 PM
    (16, 30, 18, 0),   # 4:30 PM - 6:00 PM
]


# --------- Helper Functions ---------
def is_trading_time():
    """Check if current time is within any of the defined trading windows (EAT)"""
    # Create EAT timezone object
    eat_tz = pytz.timezone('Africa/Nairobi')  # EAT timezone
    
    # Get current time in EAT
    current_time_eat = datetime.now(eat_tz)
    current_hour = current_time_eat.hour
    current_minute = current_time_eat.minute
    
    # Convert current time to minutes since midnight for easier comparison
    current_time_minutes = current_hour * 60 + current_minute
    
    # Check if within any trading window
    is_within_hours = False
    active_window = None
    
    for start_hour, start_min, end_hour, end_min in TRADING_WINDOWS:
        window_start = start_hour * 60 + start_min
        window_end = end_hour * 60 + end_min
        
        if window_start <= current_time_minutes < window_end:
            is_within_hours = True
            active_window = f"{start_hour:02d}:{start_min:02d} - {end_hour:02d}:{end_min:02d}"
            break
    
    # Debug print to show current time
    print(f"Current EAT time: {current_time_eat.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print(f"Trading windows: 4:00-5:00 AM | 10:00-11:00 AM | 2:30-4:00 PM | 4:30-6:00 PM")
    
    if is_within_hours:
        print(f"Currently within trading window: {active_window}")
    else:
        print(f"Outside all trading windows")
    
    return is_within_hours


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

    print(f"{symbol}: RSI={rsi:.2f}, MA={ma:.5f}, Price={last_price:.5f}")

    if rsi > 50 and last_price > ma:
        print(f"BUY signal for {symbol}: RSI bullish ({rsi:.2f}) + Price above MA")
        return "buy"
    elif rsi < 50 and last_price < ma:
        print(f"SELL signal for {symbol}: RSI bearish ({rsi:.2f}) + Price below MA")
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
        "comment": "RSI-MA-Trailing-Bot",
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


def manage_trailing_stops():
    """
    Manage trailing stops for all open positions.
    This function checks each open position and adjusts the stop loss
    if the price has moved favorably beyond the trailing start threshold.
    """
    if not TRAILING_STOP_ENABLED:
        return
    
    positions = mt5.positions_get()
    
    if positions is None or len(positions) == 0:
        return
    
    print(f"\n--- Managing Trailing Stops for {len(positions)} position(s) ---")
    
    for position in positions:
        symbol = position.symbol
        position_type = position.type  # 0 = BUY, 1 = SELL
        open_price = position.price_open
        current_sl = position.sl
        ticket = position.ticket
        
        # Get current market price
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            continue
        
        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is None:
            continue
        
        point = symbol_info.point
        
        # Calculate current profit in pips
        if position_type == 0:  # BUY position
            current_price = tick.bid
            profit_pips = (current_price - open_price) / point
            
            # Check if we should start trailing
            if profit_pips >= TRAILING_START_PIPS:
                # Calculate new stop loss (trail by TRAILING_STOP_DISTANCE_PIPS)
                new_sl = current_price - (TRAILING_STOP_DISTANCE_PIPS * point)
                
                # Only move SL up, never down
                if new_sl > current_sl:
                    modify_position_sl(ticket, symbol, new_sl)
                    print(f"{symbol} BUY: Profit={profit_pips:.1f} pips, Moved SL from {current_sl:.5f} to {new_sl:.5f}")
                else:
                    print(f"{symbol} BUY: Profit={profit_pips:.1f} pips, SL already optimal at {current_sl:.5f}")
            else:
                print(f"{symbol} BUY: Profit={profit_pips:.1f} pips, Waiting for {TRAILING_START_PIPS} pips to start trailing")
        
        else:  # SELL position
            current_price = tick.ask
            profit_pips = (open_price - current_price) / point
            
            # Check if we should start trailing
            if profit_pips >= TRAILING_START_PIPS:
                # Calculate new stop loss (trail by TRAILING_STOP_DISTANCE_PIPS)
                new_sl = current_price + (TRAILING_STOP_DISTANCE_PIPS * point)
                
                # Only move SL down, never up
                if current_sl == 0 or new_sl < current_sl:
                    modify_position_sl(ticket, symbol, new_sl)
                    print(f"{symbol} SELL: Profit={profit_pips:.1f} pips, Moved SL from {current_sl:.5f} to {new_sl:.5f}")
                else:
                    print(f"{symbol} SELL: Profit={profit_pips:.1f} pips, SL already optimal at {current_sl:.5f}")
            else:
                print(f"{symbol} SELL: Profit={profit_pips:.1f} pips, Waiting for {TRAILING_START_PIPS} pips to start trailing")


def modify_position_sl(ticket, symbol, new_sl):
    """Modify the stop loss of an open position"""
    
    # Get the position
    position = mt5.positions_get(ticket=ticket)
    if position is None or len(position) == 0:
        print(f"Position {ticket} not found")
        return False
    
    position = position[0]
    
    request = {
        "action": mt5.TRADE_ACTION_SLTP,
        "symbol": symbol,
        "sl": new_sl,
        "tp": position.tp,  # Keep existing TP
        "position": ticket,
        "magic": 100234,
    }
    
    result = mt5.order_send(request)
    
    if result.retcode != mt5.TRADE_RETCODE_DONE:
        print(f"Failed to modify SL for {symbol}: {result.retcode}, {result.comment}")
        return False
    else:
        print(f"SL modified successfully for {symbol}")
        return True


def display_open_positions():
    """Display information about all open positions"""
    positions = mt5.positions_get()
    
    if positions is None or len(positions) == 0:
        print("No open positions")
        return
    
    print(f"\n=== OPEN POSITIONS ({len(positions)}) ===")
    
    for position in positions:
        symbol = position.symbol
        position_type = "BUY" if position.type == 0 else "SELL"
        volume = position.volume
        open_price = position.price_open
        current_price = position.price_current
        profit = position.profit
        sl = position.sl
        tp = position.tp
        
        print(f"  {symbol} {position_type} {volume} lots | Open: {open_price:.5f} | Current: {current_price:.5f} | Profit: ${profit:.2f} | SL: {sl:.5f} | TP: {tp:.5f}")


# --------- Main Loop ---------
print("Starting RSI-MA Trading Bot with Trailing Stop Loss...")
print(f"Trading Windows (EAT):")
print(f"  1. 04:00 AM - 05:00 AM (Early London open)")
print(f"  2. 10:00 AM - 11:00 AM (London/New York overlap)")
print(f"  3. 02:30 PM - 04:00 PM (US session)")
print(f"  4. 04:30 PM - 06:00 PM (Late US session)")
print(f"Trailing Stop: {'ENABLED' if TRAILING_STOP_ENABLED else 'DISABLED'}")
if TRAILING_STOP_ENABLED:
    print(f"  - Start trailing after: {TRAILING_START_PIPS} pips profit")
    print(f"  - Trail distance: {TRAILING_STOP_DISTANCE_PIPS} pips behind price")
print("Bot will check for signals every 10 minutes...")
print("Checking supported filling modes for symbols...")

# Check filling modes for all symbols at startup
for symbol in symbols:
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info:
        filling_mode = get_filling_mode(symbol)
        print(f"{symbol}: Using filling mode {filling_mode}")

print("\nStarting trading loop...")

while True:
    print(f"\n{'='*70}")
    print(f"--- Checking conditions at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---")
    print(f"{'='*70}")
    
    # Display current open positions
    display_open_positions()
    
    # Manage trailing stops for open positions
    if TRAILING_STOP_ENABLED:
        manage_trailing_stops()
    
    # First check if we're within trading hours
    if not is_trading_time():
        print("Outside trading hours - No new trades will be executed")
        print("(Trailing stops still active for existing positions)")
    elif is_news_time():
        print("News time detected - No new trades will be executed")
        print("(Trailing stops still active for existing positions)")
    else:
        print("Within trading hours - Checking for signals...")
        for symbol in symbols:
            signal = get_signal(symbol)
            if signal:
                print(f"TRADING SIGNAL: {symbol} - {signal.upper()}")
                open_trade(symbol, signal)
            else:
                print(f"No signal for {symbol}")
    
    print(f"\nSleeping for 10 minutes... Next check at {datetime.fromtimestamp(time.time() + 600).strftime('%Y-%m-%d %H:%M:%S')}")
    time.sleep(600)  # Check every 10 minutes (600 seconds)