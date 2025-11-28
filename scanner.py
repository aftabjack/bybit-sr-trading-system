"""
CONTINUOUS MARKET SCANNER
=========================

Scans all symbols every 5 minutes for trading opportunities.
Alerts you when high-probability setups appear.

Usage:
    python scanner.py

    Press Ctrl+C to stop
"""

import sys
sys.path.append('bybit_collector')

from wrapper import BybitSRWrapper
import time
from datetime import datetime


class TradingScanner:
    def __init__(self):
        self.wrapper = BybitSRWrapper()
        self.symbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT']
        self.scan_interval = 300  # 5 minutes in seconds

    def scan(self):
        """Scan all symbols for opportunities"""
        print("\n" + "="*70)
        print(f"MARKET SCAN - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*70 + "\n")

        opportunities = []

        for symbol in self.symbols:
            try:
                # Get 5min S/R analysis
                result = self.wrapper.get_sr(symbol, 5, reload_data=True)
                signal = result['trading_signal']

                # Check for actionable signals
                if signal['signal'] in ['LONG', 'SHORT']:
                    # Require minimum 2:1 risk/reward ratio
                    if signal.get('risk_reward_ratio', 0) >= 2:
                        opportunities.append({
                            'symbol': symbol,
                            'signal': signal['signal'],
                            'price': signal['current_price'],
                            'stop': signal['stop_loss'],
                            'target': signal['target'],
                            'rr': signal['risk_reward_ratio'],
                            'in_zone': signal['in_support_zone'] or signal['in_resistance_zone'],
                            'in_support': signal['in_support_zone'],
                            'in_resistance': signal['in_resistance_zone']
                        })

            except Exception as e:
                print(f"⚠ Error scanning {symbol}: {e}")
                continue

        # Display results
        self.display_opportunities(opportunities)

        return opportunities

    def display_opportunities(self, opportunities):
        """Display found opportunities"""
        if opportunities:
            print(f"✅ FOUND {len(opportunities)} TRADING OPPORTUNITIES\n")

            for i, opp in enumerate(opportunities, 1):
                # Status indicator
                if opp['in_zone']:
                    status = "🔥 READY TO TRADE"
                else:
                    status = "⏳ Approaching Zone"

                # Signal emoji
                emoji = "🟢" if opp['signal'] == 'LONG' else "🔴"

                print(f"{i}. {emoji} {opp['signal']} {opp['symbol']}")
                print(f"   Status: {status}")
                print(f"   Entry: ${opp['price']:,.2f}")
                print(f"   Stop Loss: ${opp['stop']:,.2f}")
                print(f"   Target: ${opp['target']:,.2f}")
                print(f"   Risk/Reward: 1:{opp['rr']:.2f}")

                # Additional context
                if opp['in_support']:
                    print(f"   💡 Price in support zone - potential bounce")
                elif opp['in_resistance']:
                    print(f"   💡 Price in resistance zone - potential rejection")

                print()

            # Alert for ready trades
            ready_trades = [o for o in opportunities if o['in_zone']]
            if ready_trades:
                print("⚡" * 35)
                print(f"🔥 {len(ready_trades)} SETUP(S) READY FOR ENTRY!")
                print("⚡" * 35)

        else:
            print("⚪ NO OPPORTUNITIES FOUND")
            print("All symbols are in neutral zones or have poor risk/reward ratios.\n")

    def run(self):
        """Run continuous scanner"""
        print("\n" + "="*70)
        print("TRADING SCANNER STARTED")
        print("="*70)
        print(f"Scanning: {', '.join(self.symbols)}")
        print(f"Interval: Every {self.scan_interval // 60} minutes")
        print(f"Minimum R/R: 2:1")
        print("\nPress Ctrl+C to stop\n")

        scan_count = 0

        try:
            while True:
                scan_count += 1
                print(f"\n[Scan #{scan_count}]")

                # Perform scan
                opportunities = self.scan()

                # Wait for next scan
                if scan_count == 1:
                    print(f"\n💤 Waiting {self.scan_interval // 60} minutes until next scan...")
                else:
                    print(f"\n💤 Next scan in {self.scan_interval // 60} minutes...")

                time.sleep(self.scan_interval)

        except KeyboardInterrupt:
            print("\n\n" + "="*70)
            print("SCANNER STOPPED")
            print("="*70)
            print(f"Total scans performed: {scan_count}")
            print("\nThank you for using the Bybit S/R Trading Scanner!")
            print("="*70 + "\n")


def quick_scan():
    """Perform a single quick scan"""
    scanner = TradingScanner()
    scanner.scan()


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Bybit S/R Trading Scanner')
    parser.add_argument('--once', action='store_true',
                       help='Run single scan and exit')
    parser.add_argument('--interval', type=int, default=5,
                       help='Scan interval in minutes (default: 5)')

    args = parser.parse_args()

    scanner = TradingScanner()

    if args.once:
        # Single scan mode
        quick_scan()
    else:
        # Continuous mode
        scanner.scan_interval = args.interval * 60
        scanner.run()


if __name__ == "__main__":
    main()
