# MetaTrader 5 Trading Bot Network

A collection of automated trading bots for MetaTrader 5 (MT5) that use various technical indicators to generate trading signals across multiple currency pairs and commodities.

## 📋 Overview

This repository contains multiple trading bot implementations, each using different combinations of technical indicators and strategies:

- **RSI + MA Bot** - Uses Relative Strength Index and Moving Average
- **RSI + Stochastic + EMA Bot** - Enhanced strategy with multiple indicators
- **Modified versions** - Optimized variations with different parameters and timeframes

## 🤖 Available Bots

### 1. `rsi_ma_bot.py`
**Strategy:** RSI + Moving Average (H1 Timeframe)
- **Indicators:** RSI (14), MA (50)
- **Timeframe:** 1 Hour (H1)
- **Check Interval:** Every 10 minutes
- **Signal Logic:**
  - **BUY:** RSI > 50 AND Price > MA
  - **SELL:** RSI < 50 AND Price < MA

### 2. `rsi_mab_bot2.py`
**Strategy:** RSI + Stochastic + EMA (M5 Timeframe)
- **Indicators:** RSI (14), EMA (200), Stochastic (14, 3, 3)
- **Timeframe:** 5 Minutes (M5)
- **Check Interval:** Every 5 minutes
- **Signal Logic:**
  - **BUY:** Stochastic %K < 20 (oversold) AND RSI > 50 AND Price > EMA200
  - **SELL:** Stochastic %K > 70 (overbought) AND RSI < 50 AND Price < EMA200

### 3. `rsi_mab_bot3.py`, `rsi_mab_bot4.py`, `rsi_mab_bot4(modified).py`
Modified versions with different parameter optimizations and enhancements.

### 4. `rsi_mab_bot(1_small).py`
Compact version with streamlined code.

## 🎯 Supported Trading Pairs

The bots trade the following symbols (varies by bot version):
- **Forex:** EURUSD, GBPUSD, GBPJPY, AUDUSD, USDJPY, USDCNH, AUDCAD, AUDNZD, AUDJPY, AUDSDG
- **Commodities:** XAUUSD (Gold)

## ⚙️ Configuration

### Default Parameters
```python
lot_size = 0.01              # Minimum lot size
risk_per_trade = 0.20        # 20% risk per trade
stop_loss_pips = 100         # 100 pips stop loss
take_profit_pips = 150       # 150 pips take profit
```

### MT5 Path Configuration
Update the MT5 installation path in each bot:
```python
MT5_PATH = r"C:\Program Files\MetaTrader 5\terminal64.exe"
```

## 🚀 Installation

### Prerequisites
1. **MetaTrader 5** - Download and install from [MetaQuotes](https://www.metatrader5.com/)
2. **Python 3.8+** - Download from [python.org](https://www.python.org/)
3. **Trading Account** - Demo or live MT5 account

### Setup Steps

1. **Clone or download this repository**
   ```bash
   cd "c:\Users\admin\Desktop\My workspace\bot_network"
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. **Install required packages**
   ```bash
   pip install MetaTrader5 pandas
   ```

4. **Configure MT5 path**
   - Open the bot file you want to use
   - Update `MT5_PATH` to match your MT5 installation location

5. **Login to MT5**
   - Open MetaTrader 5
   - Login to your trading account
   - Ensure the platform is running before starting any bot

## 📊 Usage

### Running a Bot

1. **Activate virtual environment** (if using one)
   ```bash
   .venv\Scripts\activate
   ```

2. **Run the desired bot**
   ```bash
   python rsi_ma_bot.py
   ```
   or
   ```bash
   python rsi_mab_bot2.py
   ```

3. **Monitor the output**
   - The bot will display initialization status
   - Signal checks and trade executions will be logged
   - Keep the terminal window open while the bot runs

### Stopping a Bot
- Press `Ctrl+C` in the terminal to stop the bot gracefully

## 🔧 Features

### ✅ Implemented Features
- **Multi-symbol trading** - Monitors multiple pairs simultaneously
- **Dynamic lot sizing** - Calculates position size based on risk percentage
- **Automatic filling mode detection** - Adapts to broker requirements
- **Stop Loss & Take Profit** - Automatic risk management
- **News filter placeholder** - Ready for news calendar integration
- **Detailed logging** - Real-time signal and trade information

### 🔄 Risk Management
- Position sizing based on account balance and risk percentage
- Fixed stop loss and take profit levels
- Maximum deviation handling for order execution
- Fallback filling modes for compatibility

## ⚠️ Important Notes

### Before Trading
1. **Test on Demo Account First** - Always test bots on a demo account before using real money
2. **Understand the Strategy** - Make sure you understand how each bot generates signals
3. **Monitor Performance** - Regularly check bot performance and adjust parameters as needed
4. **Check Broker Compatibility** - Ensure your broker supports automated trading

### Risk Warnings
- **Trading involves risk** - You can lose money trading forex and CFDs
- **Past performance ≠ Future results** - Historical results don't guarantee future profits
- **Use proper risk management** - Never risk more than you can afford to lose
- **Monitor your bots** - Automated trading still requires supervision

### Technical Considerations
- **Keep MT5 running** - The bot requires MT5 to be open and logged in
- **Stable internet connection** - Ensure reliable connectivity
- **Sufficient margin** - Maintain adequate account balance for trading
- **Broker restrictions** - Some brokers may limit automated trading

## 📁 Project Structure

```
bot_network/
├── .venv/                          # Virtual environment (if created)
├── rsi_ma_bot.py                   # RSI + MA strategy (H1)
├── rsi_mab_bot2.py                 # RSI + Stochastic + EMA (M5)
├── rsi_mab_bot3.py                 # Modified version 3
├── rsi_mab_bot4.py                 # Modified version 4
├── rsi_mab_bot4(modified).py       # Enhanced version 4
├── rsi_mab_bot(1_small).py         # Compact version
├── try.py                          # Test/experimental file
└── README.md                       # This file
```

## 🛠️ Customization

### Modifying Trading Parameters
Edit the parameters section in any bot file:
```python
# Adjust these values based on your strategy
symbols = ["XAUUSD", "GBPUSD", "EURUSD"]  # Add/remove symbols
lot_size = 0.01                            # Change lot size
risk_per_trade = 0.20                      # Adjust risk (0.20 = 20%)
stop_loss_pips = 100                       # Modify SL distance
take_profit_pips = 150                     # Modify TP distance
```

### Changing Indicator Settings
```python
# Technical indicator parameters
rsi_period = 14        # RSI lookback period
ma_period = 50         # Moving average period
ema_period = 200       # EMA period (for enhanced bots)
```

### Adjusting Check Frequency
```python
# At the end of the main loop
time.sleep(600)   # 600 seconds = 10 minutes
time.sleep(300)   # 300 seconds = 5 minutes
```

## 📈 Performance Monitoring

### What to Monitor
- **Win Rate** - Percentage of profitable trades
- **Risk/Reward Ratio** - Average profit vs average loss
- **Drawdown** - Maximum account decline
- **Trade Frequency** - Number of trades per day/week

### Logging
All bots provide console output including:
- Initialization status
- Indicator values for each symbol
- Signal generation notifications
- Trade execution results
- Error messages and warnings

## 🐛 Troubleshooting

### Common Issues

**"MT5 initialization failed"**
- Ensure MT5 is installed and the path is correct
- Check that MT5 is running and logged in
- Try running the script as administrator

**"Symbol not available"**
- Verify the symbol exists in your MT5 Market Watch
- Right-click Market Watch → Show All to enable symbols
- Check symbol spelling matches your broker's naming

**"Unsupported filling mode"**
- The bot automatically tries alternative filling modes
- If all fail, contact your broker about supported order types

**"Not enough data"**
- Wait a few minutes for MT5 to load historical data
- Ensure you have an active internet connection
- Check that the symbol is actively trading

## 📝 License

This project is provided as-is for educational and research purposes. Use at your own risk.

## 🤝 Contributing

Feel free to fork this repository and submit pull requests with improvements or new bot strategies.

## 📧 Support

For issues or questions:
1. Check the troubleshooting section above
2. Review MT5 and MetaTrader5 Python library documentation
3. Test on demo account first before reporting issues

---

**Disclaimer:** This software is for educational purposes only. Trading financial instruments carries risk. The authors are not responsible for any financial losses incurred while using these bots.
