# Demo Files Guide

This folder contains 3 demo files to help you get started quickly.

---

## Files Overview

### 1. **quick_start.py** - Fastest Way to Check S/R (30 seconds)

**Use this when**: You want to quickly check support/resistance for one symbol

**Usage**:
```bash
python quick_start.py
```

**What it does**:
- Shows current price
- Lists all support zones
- Lists all resistance zones
- Shows nearest levels
- Gives you a quick trading decision (LONG/SHORT/WAIT)

**Customize**:
```python
# Edit these lines in quick_start.py:
symbol = 'BTCUSDT'  # Change to: ETHUSDT, SOLUSDT, XRPUSDT
interval = 5         # Change to: 5 or 60
```

---

### 2. **demo.py** - Complete Interactive Tutorial

**Use this when**: You're learning the system for the first time

**Usage**:
```bash
python demo.py
```

**What it shows** (8 demos):
1. Basic S/R level check
2. Trading signals (entry/stop/target)
3. Multi-timeframe confluence analysis
4. Scan all symbols for opportunities
5. Export data to JSON files
6. Formatted output display
7. Position size calculator
8. Filter zones by strength

**Features**:
- Interactive (press Enter between demos)
- Shows practical examples
- Explains what each feature does
- Shows you how to use the API

---

### 3. **scanner.py** - Continuous Market Scanner

**Use this when**: You want to monitor all symbols automatically

**Usage**:
```bash
# Continuous scanning (every 5 minutes)
python scanner.py

# Single scan and exit
python scanner.py --once

# Custom interval (every 10 minutes)
python scanner.py --interval 10
```

**What it does**:
- Scans BTC, ETH, SOL, XRP every 5 minutes
- Shows only opportunities with 2:1+ risk/reward
- Alerts when price is IN a zone (ready to trade)
- Shows entry, stop loss, and target prices
- Runs continuously until you press Ctrl+C

**Example Output**:
```
======================================================================
MARKET SCAN - 2024-01-15 10:30:00
======================================================================

✅ FOUND 2 TRADING OPPORTUNITIES

1. 🟢 LONG BTCUSDT
   Status: 🔥 READY TO TRADE
   Entry: $45,123.00
   Stop Loss: $44,500.00
   Target: $46,800.00
   Risk/Reward: 1:2.69
   💡 Price in support zone - potential bounce

2. 🔴 SHORT ETHUSDT
   Status: ⏳ Approaching Zone
   Entry: $3,245.00
   Stop Loss: $3,320.00
   Target: $3,050.00
   Risk/Reward: 1:2.60

⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡
🔥 1 SETUP(S) READY FOR ENTRY!
⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡⚡

💤 Next scan in 5 minutes...
```

---

## Quick Start Workflow

### First Time Setup (Do Once)

```bash
# 1. Make sure PostgreSQL is running
brew services start postgresql@15

# 2. Create database
createdb bybit_data

# 3. Install dependencies
pip install -r requirements.txt
pip install -r requirements_postgres.txt

# 4. Collect data (run for 5-10 minutes)
python bybit_collector/bybit_collector.py
# Press Ctrl+C after data is collected
```

### Daily Workflow

```bash
# Option 1: Quick check one symbol
python quick_start.py

# Option 2: Scan all symbols
python scanner.py --once

# Option 3: Continuous monitoring
python scanner.py
```

---

## Common Usage Patterns

### Pattern 1: Morning Market Check
```bash
# Quick scan before trading day
python scanner.py --once
```

### Pattern 2: Active Trading Session
```bash
# Terminal 1: Keep data collector running
python bybit_collector/bybit_collector.py

# Terminal 2: Run continuous scanner
python scanner.py
```

### Pattern 3: Before Placing a Trade
```bash
# Check specific symbol
python quick_start.py
# Edit the file to change symbol
```

---

## Understanding the Output

### Support Zones (🟢)
- **Strong**: 20+ historical touches → High reliability
- **Moderate**: 10-19 touches → Medium reliability
- **Weak**: <10 touches → Lower reliability (not shown by default)

### Resistance Zones (🔴)
- Same strength classification as support
- Price tends to reverse or consolidate at these levels

### Trading Signals

**🟢 LONG Signal**:
- Price is at or near support
- Entry: Current price
- Stop: Below support zone
- Target: Next resistance zone

**🔴 SHORT Signal**:
- Price is at or near resistance
- Entry: Current price
- Stop: Above resistance zone
- Target: Next support zone

**⚪ NEUTRAL**:
- Price between zones
- Wait for price to reach a zone

### Zone Status

**🔥 READY TO TRADE**: Price is currently INSIDE the zone
**⏳ Approaching Zone**: Price is moving toward the zone but not in it yet

---

## Tips for Best Results

1. **Let data collector run**: More data = better S/R levels
   - Minimum: 5-10 minutes
   - Recommended: Keep running continuously

2. **Focus on STRONG zones**: Higher probability of price reaction

3. **Use multi-timeframe**: Check both 5min and 60min
   ```python
   from wrapper import BybitSRWrapper
   wrapper = BybitSRWrapper()
   mtf = wrapper.get_multi_timeframe_sr('BTCUSDT')
   ```

4. **Confluence zones = best trades**: When both timeframes show same zone

5. **Risk management**: Always use stop losses from the system

---

## Troubleshooting

### "Error: Could not connect to database"
```bash
# Start PostgreSQL
brew services start postgresql@15

# Create database
createdb bybit_data
```

### "Error: Table does not exist"
```bash
# Run data collector first
python bybit_collector/bybit_collector.py
# Wait 2-3 minutes, then press Ctrl+C
```

### "No opportunities found"
This is normal! It means:
- All symbols are in neutral zones (between S/R)
- Or signals have poor risk/reward (<2:1)
- Just wait and scan again later

---

## Next Steps

After trying the demos:

1. Read [USAGE_GUIDE.md](bybit_collector/USAGE_GUIDE.md) for advanced features
2. Customize [config.py](bybit_collector/config.py) for your needs
3. Integrate with your trading bot
4. Backtest strategies on historical data

---

## Support

- Full documentation: [USAGE_GUIDE.md](bybit_collector/USAGE_GUIDE.md)
- GitHub: https://github.com/aftabjack/bybit-sr-trading-system
- Main README: [README.md](README.md)

---

**Happy Trading!** 🚀
