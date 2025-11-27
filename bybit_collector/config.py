"""
Configuration file for Bybit Data Collector

Modify these settings to customize:
- Trading symbols to collect
- Time intervals for candles
- Database connection settings
- Data collection parameters
"""

import os

# ============================================================================
# BYBIT API SETTINGS
# ============================================================================

# Use testnet (True) or production (False)
USE_TESTNET = False

# ============================================================================
# TRADING SYMBOLS & INTERVALS
# ============================================================================

# Symbols to collect data for (USDT perpetual contracts)
SYMBOLS = [
    'BTCUSDT',
    'ETHUSDT',
    'SOLUSDT',
    'XRPUSDT'
]

# Intervals in minutes (e.g., 5 = 5min candles, 60 = 1hour candles)
INTERVALS = [5, 60]

# ============================================================================
# DATA COLLECTION SETTINGS
# ============================================================================

# Maximum number of historical candles to fetch per symbol-interval
TOTAL_CANDLES = 10000

# Maximum candles per API request (Bybit limit: 1000)
CANDLES_PER_REQUEST = 1000

# Maximum entries to keep per table (older entries will be deleted)
MAX_TABLE_ENTRIES = 10000

# API rate limit delay between requests (seconds)
API_RATE_LIMIT_DELAY = 0.05

# API retry settings
MAX_RETRY_ATTEMPTS = 3
RETRY_DELAY = 1  # Initial retry delay in seconds (doubles each retry)

# ============================================================================
# DATABASE SETTINGS (PostgreSQL)
# ============================================================================

DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': os.getenv('DB_PORT', '5432'),
    'database': os.getenv('DB_NAME', 'bybit_data'),
    'user': os.getenv('DB_USER', 'danish'),
    'password': os.getenv('DB_PASSWORD', '')
}

# ============================================================================
# WEBSOCKET SETTINGS
# ============================================================================

# Ping interval for WebSocket connection (seconds)
WS_PING_INTERVAL = 20

# Ping timeout for WebSocket connection (seconds)
WS_PING_TIMEOUT = 10
