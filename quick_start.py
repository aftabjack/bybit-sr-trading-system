"""
QUICK START: Check S/R Levels in 30 Seconds
=============================================

This is the fastest way to check support/resistance levels.

Usage:
    python quick_start.py
"""

import sys
sys.path.append('bybit_collector')

from wrapper import BybitSRWrapper

def main():
    print("\n" + "="*70)
    print("QUICK S/R CHECK")
    print("="*70)

    # Initialize wrapper
    wrapper = BybitSRWrapper()

    # Choose your symbol
    symbol = 'BTCUSDT'  # Change this to: ETHUSDT, SOLUSDT, XRPUSDT
    interval = 5         # Change this to: 5 or 60

    print(f"\nChecking {symbol} @ {interval}min...\n")

    try:
        # Get and display S/R levels (formatted output)
        wrapper.print_sr(symbol, interval)

        # Get raw data for custom use
        result = wrapper.get_sr(symbol, interval)

        # Quick decision helper
        signal = result['trading_signal']['signal']

        print("\n" + "="*70)
        print("QUICK DECISION")
        print("="*70)

        if signal == 'LONG':
            print("\n🟢 Consider LONG position")
            print(f"   Entry: ${result['trading_signal']['current_price']:,.2f}")
            print(f"   Stop: ${result['trading_signal']['stop_loss']:,.2f}")
            print(f"   Target: ${result['trading_signal']['target']:,.2f}")

        elif signal == 'SHORT':
            print("\n🔴 Consider SHORT position")
            print(f"   Entry: ${result['trading_signal']['current_price']:,.2f}")
            print(f"   Stop: ${result['trading_signal']['stop_loss']:,.2f}")
            print(f"   Target: ${result['trading_signal']['target']:,.2f}")

        else:
            print("\n⚪ WAIT - No clear signal")
            print("   Price is between zones")

        print("\n" + "="*70 + "\n")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nQuick fixes:")
        print("  1. Start data collector: python bybit_collector/bybit_collector.py")
        print("  2. Wait 2-3 minutes for data to collect")
        print("  3. Run this script again")
        print()


if __name__ == "__main__":
    main()
