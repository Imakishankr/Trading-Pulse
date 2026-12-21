"""Session indicators on completed one-minute candles. No broker access."""
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
RULES = ('ema', 'rsi', 'macd', 'vwap', 'breakout')


def smooth(values, period, wilder=False):
    """Seed with a simple mean, return the series from the first valid value."""
    alpha = 1 / period if wilder else 2 / (period + 1)
    result = [sum(values[:period]) / period]
    for value in values[period:]:
        result.append(result[-1] + alpha * (value - result[-1]))
    return result


def direction(value, threshold=0):
    return 1 if value > threshold else -1 if value < -threshold else 0


def agreement(report, rules):
    if not rules or not report.get('current'):
        return 0
    votes = {report['votes'].get(name, 0) for name in rules}
    return votes.pop() if len(votes) == 1 else 0


def evaluate(snapshot):
    stamp = datetime.fromtimestamp(snapshot['stamp'], IST)
    minute = stamp.strftime('%H:%M')
    bars = [b for b in snapshot['minutes'] if '09:15' <= b[0] < min(minute, '15:30')]
    report = dict(count=len(bars), closed=None, current=False, values={}, votes={})
    if not bars:
        return report
    closed = bars[-1][0]
    report['closed'] = closed
    hh, mm = map(int, closed.split(':'))
    report['current'] = stamp.hour * 60 + stamp.minute - (hh * 60 + mm) == 1
    close = [b[4] for b in bars]
    p = close[-1]
    values, votes = report['values'], report['votes']
    volume = sum(b[5] for b in bars)
    if volume > 0:
        vwap = sum((b[2] + b[3] + b[4]) * b[5] / 3 for b in bars) / volume
        values['vwap'] = round(vwap, 4)
        votes['vwap'] = direction(p - vwap, 1e-9)
    if len(bars) >= 5:
        report['low'] = min(b[3] for b in bars[-5:])
    if len(bars) >= 15:
        changes = [b - a for a, b in zip(close, close[1:])]
        gain = smooth([max(d, 0) for d in changes], 14, True)[-1]
        loss = smooth([max(-d, 0) for d in changes], 14, True)[-1]
        rsi = 100 * gain / (gain + loss) if gain + loss else 50
        values['rsi'] = round(rsi, 2)
        votes['rsi'] = direction(rsi - 50, 5)
        ranges = [max(b[2], prev) - min(b[3], prev) for prev, b in zip(close, bars[1:])]
        report['atr'] = round(smooth(ranges, 14, True)[-1], 4)
    if len(bars) >= 21:
        fast, slow = (smooth(close, n)[-1] for n in (9, 21))
        values['ema'] = [round(fast, 4), round(slow, 4)]
        votes['ema'] = direction(fast - slow, 1e-9)
        ceiling = max(b[2] for b in bars[-21:-1])
        floor = min(b[3] for b in bars[-11:-1])
        if volume > 0:
            values['breakout'] = [ceiling, floor]
            votes['breakout'] = (1 if p > ceiling and fast > slow and p > vwap
                                 else -1 if p < floor or fast < slow else 0)
    if len(bars) >= 34:
        fast, slow = smooth(close, 12)[14:], smooth(close, 26)
        line = [a - b for a, b in zip(fast, slow)]
        histogram = line[-1] - smooth(line, 9)[-1]
        values['macd'] = round(histogram, 5)
        votes['macd'] = direction(histogram, 1e-9)
    return report
