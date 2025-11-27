from pybit.unified_trading import HTTP, WebSocket
import time
import signal
import sys
import psycopg2

# Import configuration
from config import (
    USE_TESTNET,
    SYMBOLS,
    INTERVALS,
    TOTAL_CANDLES,
    CANDLES_PER_REQUEST,
    MAX_TABLE_ENTRIES,
    API_RATE_LIMIT_DELAY,
    MAX_RETRY_ATTEMPTS,
    RETRY_DELAY,
    DB_CONFIG,
    WS_PING_INTERVAL,
    WS_PING_TIMEOUT
)

# Initialize Bybit session
session = HTTP(testnet=USE_TESTNET)

# Database connection objects
db_conn = None
db_cursor = None

# Runtime variables
symbols = SYMBOLS
intervals = INTERVALS
candles = CANDLES_PER_REQUEST
total_candles = TOTAL_CANDLES

remainder = total_candles % candles
full_batches = total_candles // candles

running = True

# Metrics tracking
metrics = {
    'api_requests': 0,
    'api_failures': 0,
    'api_retries': 0,
    'candles_fetched': 0,
    'candles_inserted': 0,
    'ws_updates': 0,
    'ws_errors': 0,
    'db_errors': 0,
    'start_time': None,
    'last_update': None
}


def signal_handler(sig, frame):
    global running, ws, db_conn, db_cursor
    print("\n\n🛑 Shutdown signal received...")
    running = False

    # Close WebSocket
    if ws:
        print("📡 Closing WebSocket connections...")
        ws.exit()

    # Close database connection
    if db_cursor:
        db_cursor.close()
        print("🔌 Database cursor closed")
    if db_conn:
        db_conn.close()
        print("🔌 Database connection closed")

    # Print final metrics
    print_metrics()

    print("✅ Clean shutdown complete")
    sys.exit(0)


signal.signal(signal.SIGINT, signal_handler)


def print_metrics():
    """Print current metrics"""
    if metrics['start_time'] is None:
        return

    uptime = time.time() - metrics['start_time']
    hours = int(uptime // 3600)
    minutes = int((uptime % 3600) // 60)
    seconds = int(uptime % 60)

    print("\n" + "="*60)
    print("📊 METRICS SUMMARY")
    print("="*60)
    print(f"⏱️  Uptime: {hours}h {minutes}m {seconds}s")
    print(f"📡 API Requests: {metrics['api_requests']:,}")
    print(f"🔄 API Retries: {metrics['api_retries']:,}")
    print(f"❌ API Failures: {metrics['api_failures']:,}")
    print(f"📥 Candles Fetched: {metrics['candles_fetched']:,}")
    print(f"💾 Candles Inserted: {metrics['candles_inserted']:,}")
    print(f"🔴 WebSocket Updates: {metrics['ws_updates']:,}")
    print(f"⚠️  WebSocket Errors: {metrics['ws_errors']:,}")
    print(f"❗ Database Errors: {metrics['db_errors']:,}")
    if metrics['last_update']:
        last_update_ago = int(time.time() - metrics['last_update'])
        print(f"🕐 Last Update: {last_update_ago}s ago")
    print("="*60)


def init_database():
    global db_conn, db_cursor
    db_conn = psycopg2.connect(**DB_CONFIG)
    db_cursor = db_conn.cursor()
    print(f"✅ Database connected: {DB_CONFIG['database']}@{DB_CONFIG['host']}")


def create_table(symbol: str, interval):
    if db_conn is None:
        return

    interval_str = str(interval)
    table_name = f"{symbol}_{interval_str}"

    db_cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS {table_name} (
            timestamp BIGINT PRIMARY KEY,
            open DOUBLE PRECISION NOT NULL,
            high DOUBLE PRECISION NOT NULL,
            low DOUBLE PRECISION NOT NULL,
            close DOUBLE PRECISION NOT NULL
        )
    """)

    db_cursor.execute(f"""
        CREATE INDEX IF NOT EXISTS idx_{table_name}_timestamp
        ON {table_name} (timestamp DESC)
    """)

    db_conn.commit()
    print(f"✅ Table ready: {table_name}")


def convert_historical_candle(candle: list) -> tuple:
    try:
        timestamp = int(candle[0])
        open_price = float(candle[1])
        high = float(candle[2])
        low = float(candle[3])
        close = float(candle[4])
        return (timestamp, open_price, high, low, close)
    except (ValueError, IndexError, TypeError) as e:
        print(f"⚠️ Conversion error: {e}, candle: {candle}")
        return None


def convert_websocket_candle(data: dict) -> tuple:
    try:
        timestamp = int(data.get('start', 0))
        open_price = float(data.get('open', 0))
        high = float(data.get('high', 0))
        low = float(data.get('low', 0))
        close = float(data.get('close', 0))
        return (timestamp, open_price, high, low, close)
    except (ValueError, TypeError) as e:
        print(f"⚠️ WebSocket conversion error: {e}")
        return None


def get_latest_timestamp(symbol: str, interval):
    interval_str = str(interval)
    table_name = f"{symbol}_{interval_str}"

    try:
        db_cursor.execute(f"""
            SELECT MAX(timestamp) FROM {table_name}
        """)
        result = db_cursor.fetchone()

        if result and result[0]:
            return result[0]
        return None
    except psycopg2.Error:
        return None


def historical_data(sym, interval, start_time, end_time):
    """Fetch historical candle data with retry logic"""
    for attempt in range(MAX_RETRY_ATTEMPTS):
        try:
            time.sleep(API_RATE_LIMIT_DELAY)

            metrics['api_requests'] += 1

            data_raw = session.get_kline(
                category="linear",
                symbol=sym,
                interval=interval,
                start=start_time,
                end=end_time,
                limit=CANDLES_PER_REQUEST
            )

            if data_raw:
                data = data_raw.get('result')
                symbol = data.get('symbol')
                prices = data.get('list')
                metrics['candles_fetched'] += len(prices) if prices else 0
                return prices
            else:
                return None

        except KeyError as e:
            print(f"❌ {sym}: Symbol not found or wrong category - {e}")
            metrics['api_failures'] += 1
            return None
        except Exception as e:
            if attempt < MAX_RETRY_ATTEMPTS - 1:
                retry_delay = RETRY_DELAY * (2 ** attempt)
                print(f"⚠️ {sym}: Error (attempt {attempt + 1}/{MAX_RETRY_ATTEMPTS}), retrying in {retry_delay}s... - {str(e)}")
                metrics['api_retries'] += 1
                time.sleep(retry_delay)
            else:
                print(f"❌ {sym}: Failed after {MAX_RETRY_ATTEMPTS} attempts - {str(e)}")
                metrics['api_failures'] += 1
                return None
    return None


def fetch_historical_data():
    print("🔄 Starting historical data collection...")
    print(f"Fetching up to {total_candles:,} candles per symbol-interval")
    print("="*60)

    total_candles_fetched = 0

    for symbol in symbols:
        for interval in intervals:
            print(f"\n📊 {symbol} @ {interval}min: ", end="", flush=True)

            create_table(symbol, interval)
            interval_str = str(interval)
            table_name = f"{symbol}_{interval_str}"

            interval_int = int(interval) if isinstance(interval, str) else interval

            # Calculate fresh timestamp for this iteration
            now = int(time.time() * 1000)

            latest_timestamp = None
            if db_conn is not None:
                try:
                    latest_timestamp = get_latest_timestamp(symbol, interval)
                except Exception as e:
                    print(f"⚠️ DB check failed: {e}, using default fetch... ", end="", flush=True)
                    latest_timestamp = None

            if latest_timestamp:
                print(f"📍 Found existing data, calculating gap... ", end="", flush=True)

                time_gap = now - latest_timestamp
                candles_needed = time_gap // (interval_int * 60 * 1000)

                if candles_needed <= 0:
                    print(f"✅ Already up to date (0 new candles)")
                    continue

                print(f"Need {int(candles_needed):,} new candles... ", end="", flush=True)

                fetch_start = latest_timestamp + (interval_int * 60 * 1000)
                fetch_end = now
            else:
                print(f"📭 No existing data, fetching {total_candles:,} candles... ", end="", flush=True)
                candles_needed = total_candles
                fetch_start = now - (total_candles * interval_int * 60 * 1000)
                fetch_end = now

            current_end = fetch_end
            fetched = 0
            inserted = 0

            actual_full_batches = int(candles_needed) // candles
            actual_remainder = int(candles_needed) % candles

            for _ in range(actual_full_batches):
                current_start = current_end - (candles * interval_int * 60 * 1000)
                data = historical_data(symbol, interval, current_start, current_end)

                if data is None:
                    break

                if db_conn is not None:
                    for candle_raw in data:
                        candle = convert_historical_candle(candle_raw)
                        if candle is None:
                            continue

                        timestamp, open_p, high, low, close = candle

                        try:
                            db_cursor.execute(f"""
                                INSERT INTO {table_name}
                                (timestamp, open, high, low, close)
                                VALUES (%s, %s, %s, %s, %s)
                                ON CONFLICT (timestamp) DO NOTHING
                            """, (timestamp, open_p, high, low, close))
                            if db_cursor.rowcount > 0:
                                inserted += 1
                                metrics['candles_inserted'] += 1
                        except psycopg2.Error as e:
                            print(f"\n❌ DB Error: {e}")
                            metrics['db_errors'] += 1

                    db_conn.commit()

                fetched += len(data)
                current_end = current_start

            if actual_remainder:
                current_start = current_end - (actual_remainder * interval_int * 60 * 1000)
                data = historical_data(symbol, interval, current_start, current_end)
                if data:
                    if db_conn is not None:
                        for candle_raw in data:
                            candle = convert_historical_candle(candle_raw)
                            if candle is None:
                                continue

                            timestamp, open_p, high, low, close = candle

                            try:
                                db_cursor.execute(f"""
                                    INSERT INTO {table_name}
                                    (timestamp, open, high, low, close)
                                    VALUES (%s, %s, %s, %s, %s)
                                    ON CONFLICT (timestamp) DO NOTHING
                                """, (timestamp, open_p, high, low, close))
                                if db_cursor.rowcount > 0:
                                    inserted += 1
                                    metrics['candles_inserted'] += 1
                            except psycopg2.Error as e:
                                print(f"\n❌ DB Error: {e}")
                                metrics['db_errors'] += 1

                        db_conn.commit()

                    fetched += len(data)

            if db_conn is not None:
                db_cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                count = db_cursor.fetchone()[0]
                if count > MAX_TABLE_ENTRIES:
                    db_cursor.execute(f"""
                        DELETE FROM {table_name}
                        WHERE timestamp < (
                            SELECT timestamp FROM {table_name}
                            ORDER BY timestamp DESC LIMIT 1 OFFSET {MAX_TABLE_ENTRIES - 1}
                        )
                    """)
                    db_conn.commit()
                    deleted = count - MAX_TABLE_ENTRIES
                    print(f"✅ {fetched:,} candles fetched, {inserted:,} inserted into DB (deleted {deleted} old entries)")
                else:
                    print(f"✅ {fetched:,} candles fetched, {inserted:,} inserted into DB")
            else:
                print(f"✅ {fetched:,} candles fetched (no DB)")
            total_candles_fetched += fetched

    print(f"\n{'='*60}")
    print(f"📊 Historical data collection complete!")
    print(f"Total candles fetched: {total_candles_fetched:,}")
    print(f"{'='*60}\n")


def handle_message(message):
    try:
        topic = message.get('topic', '')
        parts = topic.split('.')
        interval_ws = parts[1] if len(parts) > 1 else None
        symbol_ws = parts[2] if len(parts) > 2 else None

        data = message.get('data', [{}])[0]
        timestamp = int(data.get('start'))

        ohlcv = [
            data.get('open'),
            data.get('high'),
            data.get('low'),
            data.get('close'),
        ]

        confirm = data.get('confirm', False)

        if confirm:
            metrics['ws_updates'] += 1
            metrics['last_update'] = time.time()

            print(f"{symbol_ws}@{interval_ws}min: {ohlcv}")

            ws_data = {
                'start': timestamp,
                'open': ohlcv[0],
                'high': ohlcv[1],
                'low': ohlcv[2],
                'close': ohlcv[3]
            }
            candle = convert_websocket_candle(ws_data)

            if candle is None:
                return

            timestamp_int, open_p, high, low, close = candle
            interval_str = str(interval_ws)
            table_name = f"{symbol_ws}_{interval_str}"

            if db_conn is not None:
                try:
                    db_cursor.execute(f"""
                        INSERT INTO {table_name}
                        (timestamp, open, high, low, close)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (timestamp) DO NOTHING
                    """, (timestamp_int, open_p, high, low, close))

                    if db_cursor.rowcount > 0:
                        metrics['candles_inserted'] += 1

                    db_conn.commit()

                    db_cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                    count = db_cursor.fetchone()[0]
                    if count > MAX_TABLE_ENTRIES:
                        db_cursor.execute(f"""
                            DELETE FROM {table_name}
                            WHERE timestamp < (
                                SELECT timestamp FROM {table_name}
                                ORDER BY timestamp DESC LIMIT 1 OFFSET {MAX_TABLE_ENTRIES - 1}
                            )
                        """)
                        db_conn.commit()
                        print(f"🗑️ Deleted old candles: {symbol_ws}@{interval_ws}min (kept latest {MAX_TABLE_ENTRIES})")

                except psycopg2.Error as e:
                    print(f"❌ DB Error for {symbol_ws}@{interval_ws}min: {e}")
                    metrics['db_errors'] += 1

    except Exception as e :
        print(f"❌ WebSocket error: {e}")
        metrics['ws_errors'] += 1


if __name__ == "__main__":
    # Initialize metrics start time
    metrics['start_time'] = time.time()

    try:
        init_database()
    except Exception as e:
        print(f"⚠️ Database initialization failed: {e}")
        print(f"⚠️ Continuing without database (data will not be stored)...")
        db_conn = None
        db_cursor = None

    fetch_historical_data()

    ws = WebSocket(testnet=USE_TESTNET, channel_type='linear', ping_interval=WS_PING_INTERVAL, ping_timeout=WS_PING_TIMEOUT)

    for symbol in symbols:
        for interval in intervals:
            ws.kline_stream(interval=interval, symbol=symbol, callback=handle_message)
            print(f"✅ Subscribed: {symbol} @ {interval}min")

    print("\n🔴 WebSocket streaming active. Press Ctrl+C to stop.")
    print("💡 Metrics will be displayed on shutdown.\n")

    try:
        while running:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        # Cleanup on normal exit
        if db_cursor:
            db_cursor.close()
        if db_conn:
            db_conn.close()
        if ws:
            ws.exit()
        print_metrics()





