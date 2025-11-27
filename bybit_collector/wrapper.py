"""
Main Wrapper for Bybit Data Collection & SR Analysis
Simple API: Just call get_sr(symbol, interval)
"""

from sr_calculator import SRCalculator, TIMEFRAME_CONFIGS
from typing import Dict, List, Optional
import json


class BybitSRWrapper:
    """
    Simple wrapper for getting Support & Resistance levels

    Usage:
        wrapper = BybitSRWrapper()
        result = wrapper.get_sr('BTCUSDT', 5)
        print(result['support'])
        print(result['resistance'])
    """

    def __init__(self):
        """Initialize wrapper"""
        self.calculators = {}  # Cache calculators by (symbol, interval)

    def get_sr(self, symbol: str, interval: int,
               reload_data: bool = False) -> Dict:
        """
        Get Support & Resistance levels for symbol and interval

        Args:
            symbol: Trading symbol (e.g., 'BTCUSDT', 'ETHUSDT')
            interval: Interval in minutes (5 or 60)
            reload_data: Force reload data from database

        Returns:
            {
                'symbol': 'BTCUSDT',
                'interval': 5,
                'current_price': 45000.0,
                'resistance': [zone1, zone2, ...],
                'support': [zone1, zone2, ...],
                'nearest_resistance': zone,
                'nearest_support': zone,
                'trading_signal': {...}
            }
        """
        key = (symbol, interval)

        # Get or create calculator
        if key not in self.calculators or reload_data:
            self.calculators[key] = SRCalculator(symbol, interval)
            self.calculators[key].load_data_from_db()

        calc = self.calculators[key]

        # Calculate zones
        zones = calc.calculate_zones()

        # Get nearest zones
        nearest = calc.get_nearest_zones(n=1)

        # Get trading signals
        signals = calc.get_trading_signals()

        return {
            'symbol': symbol,
            'interval': interval,
            'current_price': calc.current_price,
            'resistance': zones['resistance'],
            'support': zones['support'],
            'nearest_resistance': nearest['nearest_resistance'][0] if nearest['nearest_resistance'] else None,
            'nearest_support': nearest['nearest_support'][0] if nearest['nearest_support'] else None,
            'trading_signal': signals,
            'metadata': zones['metadata']
        }

    def print_sr(self, symbol: str, interval: int):
        """Print SR zones in a nice format"""
        result = self.get_sr(symbol, interval)

        calc = self.calculators[(symbol, interval)]
        calc.print_zones()

        # Print trading signal
        signal = result['trading_signal']
        print("\n" + "="*70)
        print("TRADING SIGNAL")
        print("="*70)
        print(f"Current Price: ${signal['current_price']:,.2f}")

        if signal['in_support_zone']:
            print(f"\n🟢 PRICE IN SUPPORT ZONE")
        if signal['in_resistance_zone']:
            print(f"\n🔴 PRICE IN RESISTANCE ZONE")

        if signal['signal']:
            print(f"\n💡 Signal: {signal['signal']}")
            if signal['stop_loss']:
                print(f"   Stop Loss: ${signal['stop_loss']:,.2f}")
            if signal['target']:
                print(f"   Target: ${signal['target']:,.2f}")

        if signal['nearest_support']:
            ns = signal['nearest_support']
            print(f"\n📍 Nearest Support: ${ns['center']:,.2f}")
            print(f"   Zone: ${ns['lower']:,.2f} - ${ns['upper']:,.2f}")
            print(f"   Strength: {ns['strength'].upper()} ({ns['touches']} touches)")

        if signal['nearest_resistance']:
            nr = signal['nearest_resistance']
            print(f"\n📍 Nearest Resistance: ${nr['center']:,.2f}")
            print(f"   Zone: ${nr['lower']:,.2f} - ${nr['upper']:,.2f}")
            print(f"   Strength: {nr['strength'].upper()} ({nr['touches']} touches)")

        print("\n" + "="*70 + "\n")

    def get_multi_timeframe_sr(self, symbol: str) -> Dict:
        """
        Get SR for both 5min and 60min timeframes

        Returns confluence zones where both timeframes agree
        """
        result_5m = self.get_sr(symbol, 5)
        result_60m = self.get_sr(symbol, 60)

        # Find confluence zones
        confluence_support = []
        confluence_resistance = []

        # Check for overlapping zones (within 0.5% of each other)
        for zone_60m in result_60m['support']:
            for zone_5m in result_5m['support']:
                if abs(zone_60m['center'] - zone_5m['center']) / zone_60m['center'] < 0.005:
                    confluence_support.append({
                        '60min': zone_60m,
                        '5min': zone_5m,
                        'avg_center': (zone_60m['center'] + zone_5m['center']) / 2,
                        'combined_touches': zone_60m['touches'] + zone_5m['touches']
                    })

        for zone_60m in result_60m['resistance']:
            for zone_5m in result_5m['resistance']:
                if abs(zone_60m['center'] - zone_5m['center']) / zone_60m['center'] < 0.005:
                    confluence_resistance.append({
                        '60min': zone_60m,
                        '5min': zone_5m,
                        'avg_center': (zone_60m['center'] + zone_5m['center']) / 2,
                        'combined_touches': zone_60m['touches'] + zone_5m['touches']
                    })

        return {
            'symbol': symbol,
            'current_price': result_60m['current_price'],
            '5min': result_5m,
            '60min': result_60m,
            'confluence_support': confluence_support,
            'confluence_resistance': confluence_resistance
        }

    def export_to_json(self, symbol: str, interval: int, filename: str):
        """Export SR data to JSON file"""
        result = self.get_sr(symbol, interval)

        # Convert datetime objects to strings
        def serialize(obj):
            if hasattr(obj, 'isoformat'):
                return obj.isoformat()
            return obj

        with open(filename, 'w') as f:
            json.dump(result, f, indent=2, default=serialize)

        print(f"✅ Exported to {filename}")


# Simple function interface
def get_sr(symbol: str, interval: int) -> Dict:
    """
    Simple function to get SR levels

    Usage:
        from wrapper import get_sr
        result = get_sr('BTCUSDT', 5)
    """
    wrapper = BybitSRWrapper()
    return wrapper.get_sr(symbol, interval)


if __name__ == "__main__":
    print("="*70)
    print("BYBIT SUPPORT & RESISTANCE CALCULATOR")
    print("="*70)

    # Create wrapper
    wrapper = BybitSRWrapper()

    # Example 1: Get SR for BTCUSDT 5min
    print("\n📊 Example 1: BTCUSDT @ 5min\n")
    wrapper.print_sr('BTCUSDT', 5)

    # Example 2: Get SR for BTCUSDT 60min
    print("\n📊 Example 2: BTCUSDT @ 60min\n")
    wrapper.print_sr('BTCUSDT', 60)

    # Example 3: Multi-timeframe analysis
    print("\n📊 Example 3: Multi-Timeframe Confluence\n")
    mtf = wrapper.get_multi_timeframe_sr('BTCUSDT')

    if mtf['confluence_support']:
        print("\n🎯 CONFLUENCE SUPPORT ZONES:")
        for conf in mtf['confluence_support']:
            print(f"   ${conf['avg_center']:,.2f} - "
                  f"{conf['60min']['touches']} (60m) + {conf['5min']['touches']} (5m) touches")

    if mtf['confluence_resistance']:
        print("\n🎯 CONFLUENCE RESISTANCE ZONES:")
        for conf in mtf['confluence_resistance']:
            print(f"   ${conf['avg_center']:,.2f} - "
                  f"{conf['60min']['touches']} (60m) + {conf['5min']['touches']} (5m) touches")

    # Example 4: Export to JSON
    print("\n📊 Example 4: Export to JSON\n")
    wrapper.export_to_json('BTCUSDT', 5, 'btcusdt_5m_sr.json')
