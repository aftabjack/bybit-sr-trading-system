# Complete Usage Guide - Bybit Support & Resistance System

This comprehensive guide covers everything you need to know about using the Bybit S/R trading system.

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Installation & Setup](#installation--setup)
3. [Phase 1: Data Collection](#phase-1-data-collection)
4. [Phase 2: SR Calculation](#phase-2-sr-calculation)
5. [API Reference](#api-reference)
6. [Advanced Configuration](#advanced-configuration)
7. [Trading Strategies](#trading-strategies)
8. [Performance Optimization](#performance-optimization)
9. [Troubleshooting](#troubleshooting)
10. [Code Examples](#code-examples)

---

## System Overview

### Architecture

This system consists of two main phases:

**Phase 1: Data Collection (`bybit_collector.py`)**
- Collects historical OHLC data from Bybit REST API
- Maintains live WebSocket connection for real-time updates
- Stores data in PostgreSQL with automatic deduplication
- Smart gap calculation to avoid unnecessary API calls

**Phase 2: SR Calculation (`sr_calculator.py` + `wrapper.py`)**
- Loads data from PostgreSQL
- Applies zone-based K-means clustering to identify S/R levels
- Calculates zone strength based on historical touches
- Generates trading signals with entry/stop/target prices
- Supports multi-timeframe analysis

### Data Flow

```
Bybit API → bybit_collector.py → PostgreSQL → sr_calculator.py → wrapper.py → Your Trading Bot
```

### Key Concepts

**Zone-Based Detection**
- Traditional: Single price point (e.g., $45,000.00)
- This system: Price zone (e.g., $44,730 - $45,270)
- **Why**: Prices rarely touch exact levels, zones catch nearby reactions

**K-Means Clustering**
- Machine learning algorithm that groups similar data points
- We use it to cluster highs (resistance) and lows (support)
- Automatically finds the most important price levels
- No manual selection needed

**Strength Classification**
- **Strong**: 20+ historical touches → High reliability
- **Moderate**: 10-19 touches → Medium reliability
- **Weak**: <10 touches → Lower reliability (filtered out by default)

---

## Installation & Setup

### Prerequisites

1. **PostgreSQL 15+**
   ```bash
   # macOS
   brew install postgresql@15
   brew services start postgresql@15

   # Ubuntu/Debian
   sudo apt-get install postgresql-15
   sudo systemctl start postgresql

   # Windows
   # Download from: https://www.postgresql.org/download/windows/
   ```

2. **Python 3.7+**
   ```bash
   python --version  # Check your version
   ```

### Step-by-Step Installation

1. **Create PostgreSQL Database**
   ```bash
   createdb bybit_data

   # Verify
   psql -l | grep bybit_data
   ```

2. **Install Python Dependencies**
   ```bash
   cd SR2

   # Core dependencies
   pip install -r requirements.txt

   # PostgreSQL driver
   pip install -r requirements_postgres.txt
   ```

3. **Verify Installation**
   ```bash
   python -c "import pybit, psycopg2, sklearn, pandas, numpy; print('All imports successful')"
   ```

4. **Configure Database Connection**

   Edit `bybit_collector/config.py`:
   ```python
   DB_CONFIG = {
       'host': 'localhost',
       'port': '5432',
       'database': 'bybit_data',
       'user': 'your_username',  # Change this
       'password': ''             # Add if needed
   }
   ```

5. **Test Connection**
   ```bash
   python -c "from config import DB_CONFIG; import psycopg2; conn = psycopg2.connect(**DB_CONFIG); print('Database connected!')"
   ```

---

## Phase 1: Data Collection

### Basic Usage

**Start collecting data:**
```bash
cd bybit_collector
python bybit_collector.py
```

**What happens:**
1. Connects to Bybit API
2. Fetches last 10,000 candles for each symbol-interval pair
3. Stores in PostgreSQL (auto-creates tables)
4. Starts WebSocket for live updates
5. Shows progress metrics

**Stop collecting:**
- Press `Ctrl+C` for graceful shutdown
- Wait for "Shutting down..." message
- Data is saved automatically

### Output Explained

```
======================================================================
DATA COLLECTION METRICS
======================================================================
Database: bybit_data

Symbol: BTCUSDT
  [5] Historical: 10000, WebSocket: 0, Total: 10000
  [60] Historical: 10000, WebSocket: 0, Total: 10000

Symbol: ETHUSDT
  [5] Historical: 10000, WebSocket: 0, Total: 10000
  [60] Historical: 10000, WebSocket: 0, Total: 10000
```

- **Historical**: Candles fetched via REST API
- **WebSocket**: Live updates received (only confirmed candles)
- **Total**: Sum of both sources

### Understanding WebSocket Behavior

**Important**: WebSocket only saves **confirmed candles** (when `confirm: True`).

For 5-minute candles:
- WebSocket receives ~12 updates per candle
- Only saves 1 update when candle closes (every 5 minutes)
- If you run for <5 minutes, you'll see "WebSocket: 0" (this is normal)

For 60-minute candles:
- Only saves 1 update per hour
- Need to run for 60+ minutes to see updates

### Database Tables

Each symbol-interval pair gets its own table:
- `BTCUSDT_5` - Bitcoin 5-minute candles
- `BTCUSDT_60` - Bitcoin 60-minute (1-hour) candles
- `ETHUSDT_5` - Ethereum 5-minute candles
- etc.

**View tables:**
```bash
psql -d bybit_data
\dt                              # List all tables
\d btcusdt_5                     # Describe table structure
SELECT COUNT(*) FROM btcusdt_5;  # Count rows
```

**Query data:**
```sql
-- Latest 10 candles
SELECT
    to_timestamp(timestamp/1000) as time,
    open, high, low, close
FROM btcusdt_5
ORDER BY timestamp DESC
LIMIT 10;

-- Data for specific date
SELECT * FROM btcusdt_5
WHERE timestamp >= extract(epoch from timestamp '2024-01-01')*1000
ORDER BY timestamp;
```

### Smart Gap Calculation

The collector intelligently handles data gaps:

1. **First run**: Fetches all 10,000 candles
2. **Subsequent runs**: Only fetches candles since last timestamp
3. **Gap detection**: Calculates missing candles based on interval
4. **Efficient**: Minimizes API calls

Example:
```
Last candle: 2024-01-15 10:00:00
Current time: 2024-01-15 10:30:00
Interval: 5 minutes
Gap: 6 candles (10:05, 10:10, 10:15, 10:20, 10:25, 10:30)
Action: Fetch only these 6 candles
```

### Rolling Window (10k Limit)

Each table maintains exactly 10,000 rows:
- When new candles arrive, oldest are deleted
- Keeps database size manageable
- 10k candles ≈ 34 days of 5-min data, or 208 days of 60-min data

Customize in `config.py`:
```python
MAX_TABLE_ENTRIES = 10000  # Change to your preference
```

---

## Phase 2: SR Calculation

### Basic Usage

**Method 1: Simple function**
```python
from wrapper import get_sr

result = get_sr('BTCUSDT', 5)
print(result)
```

**Method 2: Wrapper class**
```python
from wrapper import BybitSRWrapper

wrapper = BybitSRWrapper()
wrapper.print_sr('BTCUSDT', 5)
```

**Method 3: Direct calculator**
```python
from sr_calculator import SRCalculator

calc = SRCalculator('BTCUSDT', 5)
calc.load_data_from_db()
zones = calc.calculate_zones()
print(zones)
```

### Understanding SR Zones

Each zone contains:
```python
{
    'center': 45000.0,          # Central price level
    'lower': 44730.0,           # Lower bound (center - 0.6%)
    'upper': 45270.0,           # Upper bound (center + 0.6%)
    'width': 540.0,             # Total width (upper - lower)
    'touches': 35,              # Number of historical touches
    'strength': 'strong',       # strong/moderate/weak
    'distance_pct': -2.5,       # Distance from current price (%)
    'last_touch': datetime(...) # Most recent touch
}
```

### Zone Strength Levels

**Strong Zones** (20+ touches)
- High reliability for support/resistance
- Price likely to react
- Good for entry/exit points
- Use for stop-loss placement

**Moderate Zones** (10-19 touches)
- Medium reliability
- May act as support/resistance
- Consider in multi-timeframe analysis
- Good for profit targets

**Weak Zones** (<10 touches)
- Lower reliability
- Filtered out by default
- Can be included with configuration changes

### Trading Signals

The system generates signals based on current price position:

**LONG Signal**
```python
{
    'signal': 'LONG',
    'current_price': 44500.0,
    'nearest_support': {...},      # Support zone below
    'nearest_resistance': {...},   # Resistance zone above
    'stop_loss': 44200.0,          # Below support zone
    'target': 46000.0,             # At resistance zone
    'risk_reward_ratio': 5.0,      # Target gain / potential loss
    'in_support_zone': True,       # Currently in support zone
    'in_resistance_zone': False
}
```

**Signal Logic:**
- **LONG**: Price in or near support zone
  - Entry: Current price
  - Stop: Below support zone lower bound
  - Target: Nearest resistance zone center

- **SHORT**: Price in or near resistance zone
  - Entry: Current price
  - Stop: Above resistance zone upper bound
  - Target: Nearest support zone center

- **NEUTRAL**: Price between zones
  - Wait for price to reach a zone
  - Or wait for breakout confirmation

### Multi-Timeframe Analysis

**Confluence zones** = zones where multiple timeframes agree

```python
wrapper = BybitSRWrapper()
mtf = wrapper.get_multi_timeframe_sr('BTCUSDT')

# Check for confluence
if mtf['confluence_support']:
    for conf in mtf['confluence_support']:
        print(f"Strong support at ${conf['avg_center']:,.2f}")
        print(f"  60min: {conf['60min']['touches']} touches")
        print(f"  5min: {conf['5min']['touches']} touches")
        print(f"  Total: {conf['combined_touches']} touches")
```

**Why confluence matters:**
- Higher probability of price reaction
- Stronger support/resistance
- Better risk/reward ratios
- Institutional levels (large traders watching these zones)

### Example Output

```
======================================================================
SUPPORT & RESISTANCE ZONES (BTCUSDT @ 5min)
======================================================================
Current Price: $91,490.50

🟢 SUPPORT ZONES (5 found):
   S1: $87,169.87 | Zone: $86,647 - $87,693 | STRONG (463 touches) | -4.72%
   S2: $86,629.51 | Zone: $86,109 - $87,150 | STRONG (410 touches) | -5.31%
   S3: $86,038.52 | Zone: $85,521 - $86,556 | STRONG (244 touches) | -5.96%
   S4: $84,863.62 | Zone: $84,354 - $85,373 | STRONG (120 touches) | -7.24%
   S5: $84,324.08 | Zone: $83,818 - $84,830 | STRONG (83 touches) | -7.83%

🔴 RESISTANCE ZONES (0 found):
   None (price at recent highs)

======================================================================
TRADING SIGNAL
======================================================================
Current Price: $91,490.50

💡 Signal: NEUTRAL
   No clear signal - price between zones

📍 Nearest Support: $87,169.87
   Zone: $86,647.48 - $87,692.26
   Strength: STRONG (463 touches)
```

---

## API Reference

### wrapper.py

#### `get_sr(symbol, interval) -> Dict`

Simple function to get S/R levels.

**Parameters:**
- `symbol` (str): Trading pair (e.g., 'BTCUSDT', 'ETHUSDT')
- `interval` (int): Timeframe in minutes (5 or 60)

**Returns:**
```python
{
    'symbol': str,
    'interval': int,
    'current_price': float,
    'resistance': List[Dict],      # Resistance zones
    'support': List[Dict],         # Support zones
    'nearest_resistance': Dict,    # Closest resistance zone above
    'nearest_support': Dict,       # Closest support zone below
    'trading_signal': Dict,        # Trading signal
    'metadata': Dict               # Calculation metadata
}
```

**Example:**
```python
from wrapper import get_sr

result = get_sr('BTCUSDT', 5)
print(f"Price: ${result['current_price']:,.2f}")
print(f"Support zones: {len(result['support'])}")
```

---

#### `BybitSRWrapper` Class

**Methods:**

##### `get_sr(symbol, interval, reload_data=False)`

Get S/R levels with caching.

**Parameters:**
- `symbol` (str): Trading pair
- `interval` (int): Timeframe in minutes
- `reload_data` (bool): Force reload from database (default: False)

**Example:**
```python
wrapper = BybitSRWrapper()
result = wrapper.get_sr('BTCUSDT', 5)
```

---

##### `print_sr(symbol, interval)`

Print S/R zones in formatted output.

**Example:**
```python
wrapper = BybitSRWrapper()
wrapper.print_sr('BTCUSDT', 5)
```

---

##### `get_multi_timeframe_sr(symbol) -> Dict`

Get S/R for both 5min and 60min with confluence detection.

**Returns:**
```python
{
    'symbol': str,
    'current_price': float,
    '5min': Dict,                    # 5min S/R data
    '60min': Dict,                   # 60min S/R data
    'confluence_support': List[Dict],     # Overlapping support zones
    'confluence_resistance': List[Dict]   # Overlapping resistance zones
}
```

**Example:**
```python
wrapper = BybitSRWrapper()
mtf = wrapper.get_multi_timeframe_sr('BTCUSDT')

# Check for strong confluence zones
if mtf['confluence_support']:
    print("High probability support found!")
```

---

##### `export_to_json(symbol, interval, filename)`

Export S/R data to JSON file.

**Parameters:**
- `symbol` (str): Trading pair
- `interval` (int): Timeframe
- `filename` (str): Output file path

**Example:**
```python
wrapper = BybitSRWrapper()
wrapper.export_to_json('BTCUSDT', 5, 'btc_sr.json')
```

---

### sr_calculator.py

#### `SRCalculator` Class

Advanced S/R calculation with full control.

**Constructor:**
```python
SRCalculator(symbol, interval, config=None)
```

**Parameters:**
- `symbol` (str): Trading pair
- `interval` (int): Timeframe in minutes
- `config` (ZoneConfig): Optional custom configuration

**Methods:**

##### `load_data_from_db() -> pd.DataFrame`

Load OHLC data from PostgreSQL.

**Example:**
```python
calc = SRCalculator('BTCUSDT', 5)
df = calc.load_data_from_db()
print(f"Loaded {len(df)} candles")
```

---

##### `calculate_zones() -> Dict`

Calculate all S/R zones.

**Returns:**
```python
{
    'resistance': List[Dict],
    'support': List[Dict],
    'metadata': {
        'candles_analyzed': int,
        'calculation_time': datetime,
        'zone_width_pct': float
    }
}
```

**Example:**
```python
calc = SRCalculator('BTCUSDT', 5)
calc.load_data_from_db()
zones = calc.calculate_zones()
```

---

##### `get_nearest_zones(n=1) -> Dict`

Get nearest S/R zones to current price.

**Parameters:**
- `n` (int): Number of nearest zones to return (default: 1)

**Returns:**
```python
{
    'nearest_resistance': List[Dict],
    'nearest_support': List[Dict]
}
```

---

##### `get_trading_signals() -> Dict`

Get trading signals based on current price position.

**Returns:**
```python
{
    'signal': str,  # 'LONG', 'SHORT', or 'NEUTRAL'
    'current_price': float,
    'nearest_support': Dict,
    'nearest_resistance': Dict,
    'stop_loss': float,
    'target': float,
    'risk_reward_ratio': float,
    'in_support_zone': bool,
    'in_resistance_zone': bool
}
```

---

## Advanced Configuration

### Zone Configuration

Edit `sr_calculator.py` to customize zone detection:

```python
@dataclass
class ZoneConfig:
    """Configuration for zone-based clustering"""

    timeframe: str = '1h'              # Timeframe identifier
    n_clusters: int = 6                # Number of K-means clusters
    lookback_candles: int = 3000       # Candles to analyze
    zone_width_pct: float = 0.6        # Zone width as % of price
    min_touches: int = 5               # Minimum touches to be valid
    max_levels: int = 5                # Maximum zones to return
```

**Parameter Guide:**

**`n_clusters`** (default: 6)
- Number of price levels to find
- Higher = more granular levels
- Lower = fewer, stronger levels
- Recommended: 5-8

**`lookback_candles`** (default: 3000)
- Historical data to analyze
- Higher = more historical context
- Lower = faster calculation, more recent focus
- Recommended: 2000-5000

**`zone_width_pct`** (default: 0.6)
- Width of each zone as % of center price
- 0.6% = ±0.3% around center
- Higher = wider zones (more touches, less precise)
- Lower = narrower zones (fewer touches, more precise)
- Recommended: 0.45-0.6 for crypto

**`min_touches`** (default: 5)
- Minimum historical touches to be considered valid
- Higher = fewer, stronger zones
- Lower = more zones, some weaker
- Recommended: 5-10

**`max_levels`** (default: 5)
- Maximum S/R levels to return
- Only the strongest zones are kept
- Recommended: 3-7

### Custom Configuration Example

```python
from sr_calculator import SRCalculator, ZoneConfig

# Create custom config for day trading (narrower zones, recent focus)
day_trading_config = ZoneConfig(
    timeframe='5m',
    n_clusters=8,           # More granular
    lookback_candles=2000,  # Recent focus
    zone_width_pct=0.45,    # Narrower zones
    min_touches=8,          # Higher quality
    max_levels=3            # Top 3 only
)

# Use custom config
calc = SRCalculator('BTCUSDT', 5, config=day_trading_config)
calc.load_data_from_db()
zones = calc.calculate_zones()
```

### Timeframe-Specific Configs

The system includes pre-configured settings for different timeframes:

```python
TIMEFRAME_CONFIGS = {
    '5m': ZoneConfig(
        timeframe='5m',
        n_clusters=6,
        lookback_candles=3000,
        zone_width_pct=0.6,
        min_touches=5,
        max_levels=5
    ),
    '1h': ZoneConfig(
        timeframe='1h',
        n_clusters=6,
        lookback_candles=3000,
        zone_width_pct=0.6,
        min_touches=5,
        max_levels=5
    )
}
```

---

## Trading Strategies

### Strategy 1: Support Bounce

**Setup:**
1. Identify strong support zone (20+ touches)
2. Wait for price to enter zone
3. Look for bullish confirmation (green candle, volume spike)

**Entry:**
```python
result = get_sr('BTCUSDT', 5)

if result['trading_signal']['in_support_zone']:
    support = result['nearest_support']

    if support['strength'] == 'strong':
        entry = result['current_price']
        stop = support['lower'] * 0.998  # Below zone with buffer
        target = result['nearest_resistance']['center']

        print(f"LONG @ ${entry:,.2f}")
        print(f"Stop: ${stop:,.2f}")
        print(f"Target: ${target:,.2f}")
```

**Risk Management:**
- Stop loss: Below support zone lower bound
- Take profit: At nearest resistance zone
- Risk/Reward: Aim for 2:1 minimum

---

### Strategy 2: Resistance Rejection

**Setup:**
1. Identify strong resistance zone (20+ touches)
2. Wait for price to enter zone
3. Look for bearish confirmation (red candle, rejection wick)

**Entry:**
```python
result = get_sr('BTCUSDT', 5)

if result['trading_signal']['in_resistance_zone']:
    resistance = result['nearest_resistance']

    if resistance['strength'] == 'strong':
        entry = result['current_price']
        stop = resistance['upper'] * 1.002  # Above zone with buffer
        target = result['nearest_support']['center']

        print(f"SHORT @ ${entry:,.2f}")
        print(f"Stop: ${stop:,.2f}")
        print(f"Target: ${target:,.2f}")
```

---

### Strategy 3: Multi-Timeframe Confluence

**Setup:**
1. Find confluence zones (both 5min and 60min agree)
2. Wait for price to reach confluence zone
3. Higher probability setup = larger position size

**Entry:**
```python
wrapper = BybitSRWrapper()
mtf = wrapper.get_multi_timeframe_sr('BTCUSDT')

if mtf['confluence_support']:
    for conf in mtf['confluence_support']:
        # Only trade zones with high total touches
        if conf['combined_touches'] > 100:
            print(f"High probability support: ${conf['avg_center']:,.2f}")
            print(f"Total touches: {conf['combined_touches']}")

            # Calculate position size (larger for confluence)
            position_multiplier = 1.5  # 50% larger position
```

---

### Strategy 4: Breakout Trading

**Setup:**
1. Identify strong resistance zone
2. Wait for price to break above zone with volume
3. Previous resistance becomes new support

**Entry:**
```python
result = get_sr('BTCUSDT', 5)

resistance = result['nearest_resistance']
current_price = result['current_price']

# Check if price broke above resistance
if current_price > resistance['upper']:
    print("Breakout detected!")

    # Wait for retest of old resistance (now support)
    if resistance['lower'] <= current_price <= resistance['upper']:
        entry = current_price
        stop = resistance['lower'] * 0.998
        target = current_price * 1.05  # 5% profit target

        print(f"LONG breakout retest @ ${entry:,.2f}")
```

---

### Strategy 5: Range Trading

**Setup:**
1. Identify clear support and resistance zones
2. Trade bounces within the range
3. Exit if range breaks

**Entry:**
```python
result = get_sr('BTCUSDT', 5)

support = result['nearest_support']
resistance = result['nearest_resistance']

# Calculate range
range_pct = (resistance['center'] - support['center']) / support['center'] * 100

# Only trade if range is significant (e.g., >3%)
if range_pct > 3:
    current_price = result['current_price']

    # Near support = LONG
    if abs(current_price - support['center']) / support['center'] < 0.01:
        print(f"LONG range trade @ ${current_price:,.2f}")
        print(f"Target: ${resistance['center']:,.2f}")

    # Near resistance = SHORT
    elif abs(current_price - resistance['center']) / resistance['center'] < 0.01:
        print(f"SHORT range trade @ ${current_price:,.2f}")
        print(f"Target: ${support['center']:,.2f}")
```

---

## Performance Optimization

### Caching

The `BybitSRWrapper` class caches calculators to avoid reloading data:

```python
wrapper = BybitSRWrapper()

# First call: Loads data from database
result1 = wrapper.get_sr('BTCUSDT', 5)  # ~2 seconds

# Second call: Uses cached data
result2 = wrapper.get_sr('BTCUSDT', 5)  # ~0.1 seconds

# Force reload
result3 = wrapper.get_sr('BTCUSDT', 5, reload_data=True)  # ~2 seconds
```

### Database Indexing

The timestamp column is the PRIMARY KEY, which automatically creates an index for fast queries.

**Verify index:**
```sql
\d btcusdt_5

-- Should show:
--   "btcusdt_5_pkey" PRIMARY KEY, btree (timestamp)
```

### Batch Processing

Process multiple symbols efficiently:

```python
wrapper = BybitSRWrapper()
symbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT']

results = {}
for symbol in symbols:
    results[symbol] = {
        '5min': wrapper.get_sr(symbol, 5),
        '60min': wrapper.get_sr(symbol, 60)
    }

# Now analyze all results
for symbol, data in results.items():
    signal_5m = data['5min']['trading_signal']['signal']
    signal_60m = data['60min']['trading_signal']['signal']

    if signal_5m == 'LONG' and signal_60m == 'LONG':
        print(f"{symbol}: Strong LONG signal (both timeframes)")
```

---

## Troubleshooting

### Issue: "Could not connect to database"

**Cause**: PostgreSQL not running or incorrect credentials

**Solution:**
```bash
# Check PostgreSQL status
brew services list | grep postgresql

# Start PostgreSQL
brew services start postgresql@15

# Verify database exists
psql -l | grep bybit_data

# Test connection
psql -d bybit_data -c "SELECT 1"
```

---

### Issue: "Table does not exist"

**Cause**: Data collector hasn't run yet

**Solution:**
```bash
# Run collector to create tables
python bybit_collector.py

# Wait for "Historical data collection complete" message
# Press Ctrl+C to stop

# Verify tables created
psql -d bybit_data -c "\dt"
```

---

### Issue: "Not enough data for clustering"

**Cause**: Less than 500 candles in database

**Solution:**
- Run collector for longer
- Lower `lookback_candles` in configuration
- Check database: `SELECT COUNT(*) FROM btcusdt_5`

---

### Issue: "No support/resistance zones found"

**Possible causes:**
1. **Strong trending market**: All levels broken
2. **Too few candles**: Need more data
3. **Too strict configuration**: Lower `min_touches`

**Solution:**
```python
# Check how many candles you have
calc = SRCalculator('BTCUSDT', 5)
df = calc.load_data_from_db()
print(f"Candles available: {len(df)}")

# Use custom config with lower requirements
from sr_calculator import ZoneConfig

config = ZoneConfig(
    lookback_candles=2000,
    min_touches=3,  # Lower requirement
    max_levels=7    # More zones
)

calc = SRCalculator('BTCUSDT', 5, config=config)
calc.load_data_from_db()
zones = calc.calculate_zones()
```

---

### Issue: "WebSocket: 0 updates"

**This is normal!**

WebSocket only saves **confirmed candles** (when candle closes).

For 5-minute candles: Need to run ≥5 minutes to see updates
For 60-minute candles: Need to run ≥60 minutes to see updates

**Verify WebSocket is working:**
```bash
# Run for 6+ minutes
python bybit_collector.py

# Check for updates
psql -d bybit_data -c "SELECT COUNT(*) FROM btcusdt_5"

# Run query twice (5 min apart) - count should increase
```

---

### Issue: "Import error: No module named 'pybit'"

**Solution:**
```bash
pip install -r requirements.txt
pip install -r requirements_postgres.txt

# If still errors, install individually
pip install pybit psycopg2-binary scikit-learn pandas numpy
```

---

## Code Examples

### Example 1: Basic S/R Checker

```python
from wrapper import get_sr

def check_sr(symbol, interval):
    """Simple S/R checker"""
    result = get_sr(symbol, interval)

    print(f"\n{symbol} @ {interval}min")
    print(f"Current Price: ${result['current_price']:,.2f}")

    if result['nearest_support']:
        sup = result['nearest_support']
        print(f"Support: ${sup['center']:,.2f} ({sup['strength']})")

    if result['nearest_resistance']:
        res = result['nearest_resistance']
        print(f"Resistance: ${res['center']:,.2f} ({res['strength']})")

    signal = result['trading_signal']['signal']
    print(f"Signal: {signal}")

# Check multiple symbols
for symbol in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
    check_sr(symbol, 5)
```

---

### Example 2: Automated Trading Bot

```python
from wrapper import BybitSRWrapper
import time

class SimpleTradingBot:
    def __init__(self):
        self.wrapper = BybitSRWrapper()
        self.symbols = ['BTCUSDT', 'ETHUSDT']
        self.interval = 5

    def scan_for_signals(self):
        """Scan all symbols for trading signals"""
        signals = []

        for symbol in self.symbols:
            result = self.wrapper.get_sr(symbol, self.interval, reload_data=True)
            signal_data = result['trading_signal']

            if signal_data['signal'] in ['LONG', 'SHORT']:
                # Check risk/reward ratio
                if signal_data.get('risk_reward_ratio', 0) >= 2:
                    signals.append({
                        'symbol': symbol,
                        'signal': signal_data['signal'],
                        'entry': signal_data['current_price'],
                        'stop': signal_data['stop_loss'],
                        'target': signal_data['target'],
                        'rr': signal_data['risk_reward_ratio']
                    })

        return signals

    def run(self):
        """Main trading loop"""
        print("Trading bot started...")

        while True:
            try:
                signals = self.scan_for_signals()

                for sig in signals:
                    print(f"\n🚨 {sig['signal']} Signal: {sig['symbol']}")
                    print(f"   Entry: ${sig['entry']:,.2f}")
                    print(f"   Stop: ${sig['stop']:,.2f}")
                    print(f"   Target: ${sig['target']:,.2f}")
                    print(f"   R/R: 1:{sig['rr']:.2f}")

                    # Here you would place actual trade via Bybit API
                    # self.place_order(sig)

                # Wait 5 minutes before next scan
                time.sleep(300)

            except KeyboardInterrupt:
                print("\nBot stopped.")
                break
            except Exception as e:
                print(f"Error: {e}")
                time.sleep(60)

# Run bot
bot = SimpleTradingBot()
bot.run()
```

---

### Example 3: Risk Calculator

```python
from wrapper import get_sr

def calculate_position_size(symbol, interval, account_balance, risk_pct=1.0):
    """
    Calculate position size based on S/R levels

    Args:
        symbol: Trading pair
        interval: Timeframe
        account_balance: Total account balance in USD
        risk_pct: Percentage of account to risk per trade
    """
    result = get_sr(symbol, interval)
    signal = result['trading_signal']

    if signal['signal'] == 'NEUTRAL':
        print("No signal - no position calculated")
        return None

    entry = signal['current_price']
    stop = signal['stop_loss']
    target = signal['target']

    # Calculate risk per unit
    risk_per_unit = abs(entry - stop)

    # Calculate position size
    risk_amount = account_balance * (risk_pct / 100)
    position_size = risk_amount / risk_per_unit

    # Calculate potential profit
    profit_per_unit = abs(target - entry)
    potential_profit = position_size * profit_per_unit

    print(f"\n{symbol} {signal['signal']} Position Calculator")
    print(f"Account Balance: ${account_balance:,.2f}")
    print(f"Risk: {risk_pct}% (${risk_amount:,.2f})")
    print(f"\nTrade Setup:")
    print(f"  Entry: ${entry:,.2f}")
    print(f"  Stop: ${stop:,.2f}")
    print(f"  Target: ${target:,.2f}")
    print(f"\nPosition Sizing:")
    print(f"  Position Size: {position_size:.4f} {symbol[:-4]}")
    print(f"  Max Loss: ${risk_amount:,.2f}")
    print(f"  Potential Profit: ${potential_profit:,.2f}")
    print(f"  Risk/Reward: 1:{signal['risk_reward_ratio']:.2f}")

    return {
        'position_size': position_size,
        'max_loss': risk_amount,
        'potential_profit': potential_profit
    }

# Example usage
calculate_position_size('BTCUSDT', 5, account_balance=10000, risk_pct=1.0)
```

---

### Example 4: Performance Tracker

```python
from wrapper import get_sr
import json
from datetime import datetime

class PerformanceTracker:
    def __init__(self, filename='trades.json'):
        self.filename = filename
        self.trades = self.load_trades()

    def load_trades(self):
        """Load trade history from file"""
        try:
            with open(self.filename, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return []

    def save_trades(self):
        """Save trade history to file"""
        with open(self.filename, 'w') as f:
            json.dump(self.trades, f, indent=2)

    def record_trade(self, symbol, interval, entry_price, exit_price, signal_type):
        """Record a completed trade"""
        result = get_sr(symbol, interval)

        trade = {
            'timestamp': datetime.now().isoformat(),
            'symbol': symbol,
            'interval': interval,
            'signal': signal_type,
            'entry': entry_price,
            'exit': exit_price,
            'profit_pct': ((exit_price - entry_price) / entry_price) * 100,
            'support_used': result['nearest_support']['center'] if result['nearest_support'] else None,
            'resistance_used': result['nearest_resistance']['center'] if result['nearest_resistance'] else None
        }

        self.trades.append(trade)
        self.save_trades()
        print(f"Trade recorded: {trade['profit_pct']:.2f}% profit")

    def get_stats(self):
        """Calculate trading statistics"""
        if not self.trades:
            print("No trades recorded")
            return

        total_trades = len(self.trades)
        winning_trades = [t for t in self.trades if t['profit_pct'] > 0]
        losing_trades = [t for t in self.trades if t['profit_pct'] < 0]

        win_rate = len(winning_trades) / total_trades * 100
        avg_win = sum(t['profit_pct'] for t in winning_trades) / len(winning_trades) if winning_trades else 0
        avg_loss = sum(t['profit_pct'] for t in losing_trades) / len(losing_trades) if losing_trades else 0
        total_profit = sum(t['profit_pct'] for t in self.trades)

        print(f"\n📊 Trading Statistics")
        print(f"Total Trades: {total_trades}")
        print(f"Winning Trades: {len(winning_trades)}")
        print(f"Losing Trades: {len(losing_trades)}")
        print(f"Win Rate: {win_rate:.2f}%")
        print(f"Average Win: {avg_win:.2f}%")
        print(f"Average Loss: {avg_loss:.2f}%")
        print(f"Total Profit: {total_profit:.2f}%")
        print(f"Profit Factor: {abs(avg_win/avg_loss) if avg_loss != 0 else 0:.2f}")

# Example usage
tracker = PerformanceTracker()

# Record trades
tracker.record_trade('BTCUSDT', 5, entry_price=45000, exit_price=46000, signal_type='LONG')
tracker.record_trade('ETHUSDT', 5, entry_price=3000, exit_price=2950, signal_type='SHORT')

# View statistics
tracker.get_stats()
```

---

### Example 5: Multi-Symbol Scanner

```python
from wrapper import BybitSRWrapper
from datetime import datetime

def scan_all_symbols():
    """Scan all symbols for best trading opportunities"""
    wrapper = BybitSRWrapper()
    symbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT']
    intervals = [5, 60]

    opportunities = []

    print(f"\n{'='*70}")
    print(f"MARKET SCAN - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*70}\n")

    for symbol in symbols:
        for interval in intervals:
            result = wrapper.get_sr(symbol, interval)
            signal = result['trading_signal']

            # Look for strong signals with good R/R
            if signal['signal'] in ['LONG', 'SHORT']:
                if signal.get('risk_reward_ratio', 0) >= 2:
                    opportunities.append({
                        'symbol': symbol,
                        'interval': interval,
                        'signal': signal['signal'],
                        'price': signal['current_price'],
                        'rr': signal['risk_reward_ratio'],
                        'in_zone': signal['in_support_zone'] or signal['in_resistance_zone']
                    })

    # Sort by R/R ratio
    opportunities.sort(key=lambda x: x['rr'], reverse=True)

    # Display results
    if opportunities:
        print(f"Found {len(opportunities)} opportunities:\n")
        for i, opp in enumerate(opportunities, 1):
            zone_status = "✓ IN ZONE" if opp['in_zone'] else "  waiting"
            print(f"{i}. {opp['symbol']} @ {opp['interval']}min")
            print(f"   {opp['signal']} @ ${opp['price']:,.2f}")
            print(f"   R/R: 1:{opp['rr']:.2f} | {zone_status}\n")
    else:
        print("No opportunities found. Market scanning complete.\n")

    return opportunities

# Run scanner
opportunities = scan_all_symbols()
```

---

## Conclusion

This system provides a complete solution for cryptocurrency trading analysis:

1. **Automated data collection** from Bybit
2. **High-accuracy S/R detection** using zone-based clustering
3. **Trading signals** with entry/stop/target prices
4. **Multi-timeframe analysis** for higher probability setups
5. **Simple API** for easy integration with trading bots

### Next Steps

1. Run the data collector: `python bybit_collector.py`
2. Test S/R calculator: `python wrapper.py`
3. Integrate with your trading bot
4. Backtest strategies on historical data
5. Customize configuration for your trading style

### Resources

- Main README: See `../README.md`
- Configuration: `config.py`
- Source code: All `.py` files include detailed docstrings

---

**Happy Trading! 🚀**

Remember: This system is for educational purposes. Always practice proper risk management and never trade with money you cannot afford to lose.
