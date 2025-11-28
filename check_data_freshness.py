"""
Check Data Freshness - See if you're using live or old data
============================================================
"""

import sys
sys.path.append('bybit_collector')

import psycopg2
from config import DB_CONFIG
from datetime import datetime, timedelta


def check_data_freshness():
    """Check how fresh the database data is"""

    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()

    print("\n" + "="*70)
    print("DATA FRESHNESS CHECK")
    print("="*70)

    symbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT']
    intervals = [5, 60]

    now = datetime.now()
    print(f"\nCurrent Time: {now.strftime('%Y-%m-%d %H:%M:%S')}\n")

    all_fresh = True

    for symbol in symbols:
        print(f"\n{symbol}:")
        print("-" * 70)

        for interval in intervals:
            table = f"{symbol}_{interval}"

            try:
                cursor.execute(f"SELECT MAX(timestamp), COUNT(*) FROM {table}")
                result = cursor.fetchone()

                if result and result[0]:
                    latest_ts, count = result
                    latest_dt = datetime.fromtimestamp(latest_ts/1000)
                    age_minutes = (now - latest_dt).total_seconds() / 60

                    # Fresh if within 10 minutes for 5min, 65 minutes for 60min
                    fresh_threshold = 10 if interval == 5 else 65
                    is_fresh = age_minutes < fresh_threshold

                    status = "✅ LIVE" if is_fresh else f"⚠️  OLD ({age_minutes:.0f}min ago)"

                    print(f"  {interval}min: {latest_dt.strftime('%Y-%m-%d %H:%M')} | {count:,} candles | {status}")

                    if not is_fresh:
                        all_fresh = False
                else:
                    print(f"  {interval}min: ❌ No data")
                    all_fresh = False

            except Exception as e:
                print(f"  {interval}min: ❌ Table doesn't exist")
                all_fresh = False

    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)

    if all_fresh:
        print("\n✅ All data is FRESH and LIVE!")
        print("   The wrapper will use current market data.\n")
    else:
        print("\n⚠️  Data is OLD!")
        print("\nTo get LIVE data, run:")
        print("   python bybit_collector/bybit_collector.py")
        print("\nLet it run for 5-10 minutes, then press Ctrl+C")
        print("This will update your database with fresh candles.\n")

    print("="*70 + "\n")

    conn.close()


if __name__ == "__main__":
    check_data_freshness()
