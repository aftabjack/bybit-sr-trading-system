"""
DEMO: Bybit Support & Resistance Trading System
================================================

This demo shows you how to use the system step by step.
Run this file after collecting data with bybit_collector.py

Usage:
    python demo.py
"""

import sys
sys.path.append('bybit_collector')

from wrapper import get_sr, BybitSRWrapper
import json
from datetime import datetime


def demo_1_basic_sr_check():
    """Demo 1: Basic S/R Level Check"""
    print("\n" + "="*70)
    print("DEMO 1: Basic Support & Resistance Check")
    print("="*70)

    # Simple way to get S/R levels
    result = get_sr('ETHUSDT', 60
                    )

    print(f"\nSymbol: {result['symbol']}")
    print(f"Timeframe: {result['interval']} minutes")
    print(f"Current Price: ${result['current_price']:,.2f}")

    # Show support zones
    print(f"\n🟢 SUPPORT ZONES: {len(result['support'])} found")
    for i, zone in enumerate(result['support'][:3], 1):  # Show top 3
        print(f"  S{i}: ${zone['center']:,.2f} ({zone['strength']}) - {zone['touches']} touches")

    # Show resistance zones
    print(f"\n🔴 RESISTANCE ZONES: {len(result['resistance'])} found")
    for i, zone in enumerate(result['resistance'][:3], 1):  # Show top 3
        print(f"  R{i}: ${zone['center']:,.2f} ({zone['strength']}) - {zone['touches']} touches")

    # Show nearest levels
    if result['nearest_support']:
        ns = result['nearest_support']
        print(f"\n📍 Nearest Support: ${ns['center']:,.2f}")
        print(f"   Zone Range: ${ns['lower']:,.2f} - ${ns['upper']:,.2f}")
        print(f"   Distance: {ns['distance_pct']:.2f}%")

    if result['nearest_resistance']:
        nr = result['nearest_resistance']
        print(f"\n📍 Nearest Resistance: ${nr['center']:,.2f}")
        print(f"   Zone Range: ${nr['lower']:,.2f} - ${nr['upper']:,.2f}")
        print(f"   Distance: {nr['distance_pct']:.2f}%")


def demo_2_trading_signals():
    """Demo 2: Get Trading Signals"""
    print("\n" + "="*70)
    print("DEMO 2: Trading Signals")
    print("="*70)

    result = get_sr('BTCUSDT', 5)
    signal = result['trading_signal']

    print(f"\nCurrent Price: ${signal['current_price']:,.2f}")
    print(f"Signal: {signal['signal']}")

    if signal['signal'] == 'LONG':
        print("\n🟢 LONG SETUP DETECTED")
        print(f"   Entry: ${signal['current_price']:,.2f}")
        print(f"   Stop Loss: ${signal['stop_loss']:,.2f}")
        print(f"   Target: ${signal['target']:,.2f}")
        print(f"   Risk/Reward: 1:{signal['risk_reward_ratio']:.2f}")

        if signal['in_support_zone']:
            print("   ✓ Price is IN support zone - Strong setup!")
        else:
            print("   ⚠ Price approaching support zone - Wait for entry")

    elif signal['signal'] == 'SHORT':
        print("\n🔴 SHORT SETUP DETECTED")
        print(f"   Entry: ${signal['current_price']:,.2f}")
        print(f"   Stop Loss: ${signal['stop_loss']:,.2f}")
        print(f"   Target: ${signal['target']:,.2f}")
        print(f"   Risk/Reward: 1:{signal['risk_reward_ratio']:.2f}")

        if signal['in_resistance_zone']:
            print("   ✓ Price is IN resistance zone - Strong setup!")
        else:
            print("   ⚠ Price approaching resistance zone - Wait for entry")
    else:
        print("\n⚪ NO CLEAR SIGNAL")
        print("   Price is between zones - Wait for better setup")

    # Show why
    if signal['nearest_support']:
        print(f"\n   Next Support: ${signal['nearest_support']['center']:,.2f}")
    if signal['nearest_resistance']:
        print(f"   Next Resistance: ${signal['nearest_resistance']['center']:,.2f}")


def demo_3_multi_timeframe():
    """Demo 3: Multi-Timeframe Confluence Analysis"""
    print("\n" + "="*70)
    print("DEMO 3: Multi-Timeframe Confluence Analysis")
    print("="*70)

    wrapper = BybitSRWrapper()
    mtf = wrapper.get_multi_timeframe_sr('BTCUSDT')

    print(f"\nCurrent Price: ${mtf['current_price']:,.2f}")

    # Check 5min timeframe
    print("\n📊 5-Minute Timeframe:")
    print(f"   Support Zones: {len(mtf['5min']['support'])}")
    print(f"   Resistance Zones: {len(mtf['5min']['resistance'])}")

    # Check 60min timeframe
    print("\n📊 60-Minute Timeframe:")
    print(f"   Support Zones: {len(mtf['60min']['support'])}")
    print(f"   Resistance Zones: {len(mtf['60min']['resistance'])}")

    # Show confluence zones (HIGH PROBABILITY areas)
    if mtf['confluence_support']:
        print("\n🎯 CONFLUENCE SUPPORT (High Probability):")
        for conf in mtf['confluence_support']:
            print(f"   ${conf['avg_center']:,.2f}")
            print(f"      60min: {conf['60min']['touches']} touches ({conf['60min']['strength']})")
            print(f"      5min: {conf['5min']['touches']} touches ({conf['5min']['strength']})")
            print(f"      Total: {conf['combined_touches']} touches")
    else:
        print("\n   No confluence support zones found")

    if mtf['confluence_resistance']:
        print("\n🎯 CONFLUENCE RESISTANCE (High Probability):")
        for conf in mtf['confluence_resistance']:
            print(f"   ${conf['avg_center']:,.2f}")
            print(f"      60min: {conf['60min']['touches']} touches ({conf['60min']['strength']})")
            print(f"      5min: {conf['5min']['touches']} touches ({conf['5min']['strength']})")
            print(f"      Total: {conf['combined_touches']} touches")
    else:
        print("\n   No confluence resistance zones found")


def demo_4_scan_all_symbols():
    """Demo 4: Scan All Symbols for Opportunities"""
    print("\n" + "="*70)
    print("DEMO 4: Scan All Symbols for Trading Opportunities")
    print("="*70)

    wrapper = BybitSRWrapper()
    symbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT']

    opportunities = []

    for symbol in symbols:
        result = wrapper.get_sr(symbol, 5)
        signal = result['trading_signal']

        # Look for actionable signals with good risk/reward
        if signal['signal'] in ['LONG', 'SHORT']:
            if signal.get('risk_reward_ratio', 0) >= 2:  # At least 2:1 R/R
                opportunities.append({
                    'symbol': symbol,
                    'signal': signal['signal'],
                    'price': signal['current_price'],
                    'stop': signal['stop_loss'],
                    'target': signal['target'],
                    'rr': signal['risk_reward_ratio'],
                    'in_zone': signal['in_support_zone'] or signal['in_resistance_zone']
                })

    # Display results
    if opportunities:
        print(f"\n✅ Found {len(opportunities)} trading opportunities:\n")
        for i, opp in enumerate(opportunities, 1):
            zone_emoji = "✓" if opp['in_zone'] else "→"
            zone_text = "IN ZONE" if opp['in_zone'] else "Approaching"

            print(f"{i}. {opp['signal']} {opp['symbol']} {zone_emoji} {zone_text}")
            print(f"   Entry: ${opp['price']:,.2f}")
            print(f"   Stop: ${opp['stop']:,.2f}")
            print(f"   Target: ${opp['target']:,.2f}")
            print(f"   R/R: 1:{opp['rr']:.2f}\n")
    else:
        print("\n⚪ No opportunities found at the moment")
        print("   All symbols are in neutral zones or have poor R/R ratios")


def demo_5_export_json():
    """Demo 5: Export S/R Data to JSON"""
    print("\n" + "="*70)
    print("DEMO 5: Export S/R Data to JSON Files")
    print("="*70)

    wrapper = BybitSRWrapper()

    # Export for BTC
    print("\nExporting BTCUSDT data...")
    wrapper.export_to_json('BTCUSDT', 5, 'btc_5min_sr.json')
    wrapper.export_to_json('BTCUSDT', 60, 'btc_60min_sr.json')

    # Export for ETH
    print("Exporting ETHUSDT data...")
    wrapper.export_to_json('ETHUSDT', 5, 'eth_5min_sr.json')

    print("\n✅ Files created:")
    print("   - btc_5min_sr.json")
    print("   - btc_60min_sr.json")
    print("   - eth_5min_sr.json")

    # Show sample of JSON content
    print("\nSample JSON content (btc_5min_sr.json):")
    with open('btc_5min_sr.json', 'r') as f:
        data = json.load(f)
        print(f"   Symbol: {data['symbol']}")
        print(f"   Current Price: ${data['current_price']:,.2f}")
        print(f"   Support Zones: {len(data['support'])}")
        print(f"   Resistance Zones: {len(data['resistance'])}")
        print(f"   Trading Signal: {data['trading_signal']['signal']}")


def demo_6_formatted_output():
    """Demo 6: Beautiful Formatted Output"""
    print("\n" + "="*70)
    print("DEMO 6: Formatted S/R Display")
    print("="*70)

    wrapper = BybitSRWrapper()

    # This prints a nicely formatted table
    wrapper.print_sr('BTCUSDT', 5)


def demo_7_calculate_position_size():
    """Demo 7: Calculate Position Size Based on S/R"""
    print("\n" + "="*70)
    print("DEMO 7: Position Size Calculator")
    print("="*70)

    result = get_sr('BTCUSDT', 5)
    signal = result['trading_signal']

    # Trading parameters
    account_balance = 10000  # $10,000 account
    risk_percent = 1.0       # Risk 1% per trade

    print(f"\nAccount Balance: ${account_balance:,.2f}")
    print(f"Risk per Trade: {risk_percent}% (${account_balance * risk_percent / 100:,.2f})")

    if signal['signal'] in ['LONG', 'SHORT']:
        entry = signal['current_price']
        stop = signal['stop_loss']
        target = signal['target']

        # Calculate position size
        risk_per_unit = abs(entry - stop)
        risk_amount = account_balance * (risk_percent / 100)
        position_size = risk_amount / risk_per_unit

        # Calculate potential profit
        profit_per_unit = abs(target - entry)
        potential_profit = position_size * profit_per_unit

        print(f"\n{signal['signal']} Setup:")
        print(f"   Entry: ${entry:,.2f}")
        print(f"   Stop Loss: ${stop:,.2f}")
        print(f"   Target: ${target:,.2f}")
        print(f"\nPosition Sizing:")
        print(f"   Risk per Unit: ${risk_per_unit:,.2f}")
        print(f"   Position Size: {position_size:.6f} BTC")
        print(f"   Position Value: ${position_size * entry:,.2f}")
        print(f"\nRisk/Reward:")
        print(f"   Max Loss: ${risk_amount:,.2f}")
        print(f"   Potential Profit: ${potential_profit:,.2f}")
        print(f"   R/R Ratio: 1:{signal['risk_reward_ratio']:.2f}")
    else:
        print("\n⚪ No signal - No position calculated")


def demo_8_strength_based_filtering():
    """Demo 8: Filter Zones by Strength"""
    print("\n" + "="*70)
    print("DEMO 8: Filter S/R Zones by Strength")
    print("="*70)

    result = get_sr('BTCUSDT', 5)

    # Filter only STRONG zones
    strong_support = [z for z in result['support'] if z['strength'] == 'strong']
    strong_resistance = [z for z in result['resistance'] if z['strength'] == 'strong']

    print(f"\nAll Support Zones: {len(result['support'])}")
    print(f"STRONG Support Zones: {len(strong_support)}")

    if strong_support:
        print("\n🟢 STRONG SUPPORT ZONES:")
        for zone in strong_support:
            print(f"   ${zone['center']:,.2f} - {zone['touches']} touches ({zone['distance_pct']:.2f}%)")

    print(f"\nAll Resistance Zones: {len(result['resistance'])}")
    print(f"STRONG Resistance Zones: {len(strong_resistance)}")

    if strong_resistance:
        print("\n🔴 STRONG RESISTANCE ZONES:")
        for zone in strong_resistance:
            print(f"   ${zone['center']:,.2f} - {zone['touches']} touches ({zone['distance_pct']:.2f}%)")


def main():
    """Run all demos"""
    print("\n" + "="*70)
    print("BYBIT SUPPORT & RESISTANCE TRADING SYSTEM - DEMO")
    print("="*70)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    try:
        # Run all demos
        demo_1_basic_sr_check()
        input("\nPress Enter to continue to Demo 2...")

        demo_2_trading_signals()
        input("\nPress Enter to continue to Demo 3...")

        demo_3_multi_timeframe()
        input("\nPress Enter to continue to Demo 4...")

        demo_4_scan_all_symbols()
        input("\nPress Enter to continue to Demo 5...")

        demo_5_export_json()
        input("\nPress Enter to continue to Demo 6...")

        demo_6_formatted_output()
        input("\nPress Enter to continue to Demo 7...")

        demo_7_calculate_position_size()
        input("\nPress Enter to continue to Demo 8...")

        demo_8_strength_based_filtering()

        print("\n" + "="*70)
        print("DEMO COMPLETE!")
        print("="*70)
        print("\nYou've learned:")
        print("  ✓ How to get basic S/R levels")
        print("  ✓ How to read trading signals")
        print("  ✓ How to use multi-timeframe analysis")
        print("  ✓ How to scan multiple symbols")
        print("  ✓ How to export data to JSON")
        print("  ✓ How to display formatted output")
        print("  ✓ How to calculate position sizes")
        print("  ✓ How to filter zones by strength")
        print("\nNext Steps:")
        print("  1. Integrate with your trading bot")
        print("  2. Backtest strategies on historical data")
        print("  3. Customize config.py for your needs")
        print("  4. Read USAGE_GUIDE.md for advanced features")
        print("\n" + "="*70 + "\n")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure you have:")
        print("  1. Collected data: python bybit_collector/bybit_collector.py")
        print("  2. PostgreSQL running: brew services start postgresql@15")
        print("  3. Database created: createdb bybit_data")


if __name__ == "__main__":
    main()
