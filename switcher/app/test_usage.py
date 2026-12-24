"""python test_usage.py    a limit whose reset has passed is shown as free; a full week stays full"""
import sys,datetime as D; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); import usage_store as u
n=D.datetime.now(); past=(n-D.timedelta(minutes=5)).isoformat(timespec='minutes'); soon=(n+D.timedelta(hours=2)).isoformat(timespec='minutes')
m=lambda p,at:{'percent':p,'resets':'x','resets_at':at,'seen':n.isoformat()}
r=u.now({'A':{**m(100,past),'hourly':m(100,past),'weekly':m(27,soon)},'B':{**m(100,past),'hourly':m(100,past),'weekly':m(100,soon)},'C':{**m(63,soon),'hourly':m(63,soon)},'D':m(100,past),'E':{'percent':5,'seen':'bad'},'F':'junk','G':{**m(100,past),'weekly':m(100,past)}})
assert r['A']['percent']==0 and r['A']['passed'] and r['A']['weekly']['percent']==27; assert r['B']['percent']==100 and r['B']['weekly']['percent']==100; assert r['C']['percent']==63; assert r['D']['percent']==0; assert r['E']['percent']==5; assert 'F' not in r; assert r['G']['percent']==0; print('reset rule ok')
