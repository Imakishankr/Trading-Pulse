"""Read-only market interpretation and personal alert rules."""
import math
import re
import secrets
from datetime import datetime
from indicators import IST


def market_context(report):
    up, down = report['advancing'], report['declining']
    count = up + down + report['unchanged']
    score = round((up-down)*100/count, 1) if count >= 10 else None
    label = ('Insufficient coverage' if score is None else 'Positive' if score >= 20
             else 'Negative' if score <= -20 else 'Mixed')
    def usable(row):
        return (not row.get('failed') and row.get('age', 181) <= 180
                and isinstance(row.get('pct'), (int,float)) and math.isfinite(row['pct']))
    benchmark = report['indices'][0]
    sectors = []
    if usable(benchmark):
        for sector in report['sectors']:
            if usable(sector):
                sectors.append(dict(name=sector['name'], change=sector['pct'],
                                    spread=round(sector['pct']-benchmark['pct'],4)))
    sectors.sort(key=lambda x:(-x['spread'],x['name']))
    return dict(label=label,score=score,count=count,sectors=sectors)


def change(rules, data):
    action=data['action']
    if action=='remove':
        if not any(r['id']==data['id'] for r in rules):raise ValueError()
        return [r for r in rules if r['id']!=data['id']]
    if action!='create' or len(rules)>=20:raise ValueError()
    symbol,field,op=data['symbol'],data['field'],data['op']
    if not re.fullmatch(r'[A-Z0-9][A-Z0-9&-]{0,19}[.](NS|BO)',symbol):raise ValueError()
    if field not in ('price','rsi','macd','vwap','ema') or op not in ('gte','lte'):raise ValueError()
    if isinstance(data['threshold'],bool):raise ValueError()
    value=float(data['threshold'])
    if not math.isfinite(value) or abs(value)>10000000:raise ValueError()
    if field=='rsi' and not 0<=value<=100:raise ValueError()
    if field in ('price','vwap') and value<=0:raise ValueError()
    rule=dict(symbol=symbol,field=field,op=op,threshold=value)
    if any(not r.get('fired') and all(r[k]==v for k,v in rule.items()) for r in rules):raise ValueError()
    return [dict(rule,id=secrets.token_hex(12),fired=None)]+rules


def observed(rule,q,now):
    if not q or q.get('symbol')!=rule['symbol'] or q.get('cached') or not -2<=now.timestamp()-q['stamp']<=30:return None
    if now.weekday()>4 or not '09:15'<=now.strftime('%H:%M')<'15:30':return None
    field=rule['field']
    if field=='price':return q['price']
    report=q.get('analysis',{})
    if not report.get('current'):return None
    value=report.get('values',{}).get(field)
    if field=='ema' and value is not None:return round(value[0]-value[1],4)
    return value


def evaluate_rules(rules,quotes,now):
    updated=[]
    for rule in rules:
        if rule.get('fired'):
            updated.append(rule)
            continue
        value=observed(rule,quotes.get(rule['symbol']),now)
        hit=value is not None and (value>=rule['threshold'] if rule['op']=='gte' else value<=rule['threshold'])
        if hit:
            stamp=quotes[rule['symbol']]['stamp']
            rule=dict(rule,fired=datetime.fromtimestamp(stamp,IST).isoformat(timespec='seconds'),value=value)
        updated.append(rule)
    return updated
