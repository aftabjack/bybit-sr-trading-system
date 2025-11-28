
import sys
sys.path.append('bybit_collector')

from wrapper import get_sr, BybitSRWrapper
import json
from datetime import datetime

result = get_sr('BTCUSDT', 5)

print(result)