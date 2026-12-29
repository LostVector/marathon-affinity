import runpy,os
import struct
from pathlib import Path
cpu = runpy.run_path('Marathon.py')

def topology(rows):
    return cpu['masks'](b''.join(
        struct.pack('<IIIHBB2xB13x',32,0,i,group,i,core,level)
        for group,i,core,level in rows))

assert topology([(0,i,i//2,int(i<6)) for i in range(16)])==(65535,63)
# Representative hybrid layout with single-threaded efficient cores first.
assert topology([(0,i,i,0) for i in range(8)] +
                [(0,i,8+(i-8)//2,1) for i in range(8,24)])==(0xffffff,0xffff00)
assert topology([(0,0,0,1),(0,1,1,3),(0,2,2,0),(0,40,3,3)])==(
    7+(1<<40),2+(1<<40))
assert topology([(0,0,0,1), (0,1,0,1)]) == (3,3)
for bad in [[],[(0,0,0,0),(1,1,1,1)],
            [(0,0,0,0),(0,1,0,1)],[(0,0,0,1),(0,0,1,0)]]:
    try:topology(bad)
    except ValueError:continue
    raise AssertionError(bad)
print('Topology fixtures passed')

d=runpy.run_path('Watch.py')
assert d['scan']((os.getpid(),0)) is None
g=d['monitor'].__globals__
assert g['candidate'](0b0101, 0b1111)
assert not any(g['candidate'](mask, 0b1111) for mask in (0, 0b1111, 0b10001))
g.update(ALL=255, FAST=15)
class Clock:
 n=0
 def sleep(self,t):self.n+=t
 def monotonic(self):return self.n
class Flag:
 def __init__(self,f):self.exists=f
c=Clock()
events=[]
def sample(session):
 t=c.n
 if t==12:return None
 return (100, 1 if t < 15 else 2, 0x30, 0xff)
g.update(game=lambda:(1,c.n//10),active=lambda s:False,scan=sample,apply=lambda s,k: events.append(c.n) or True,time=c,stop=Flag(lambda:c.n>=50),pause=Flag(lambda:33<=c.n<34),log=print)
g['monitor']()
print(events)
assert events == [6, 26, 46]

c.n = 0
messages = []
events.clear()
g.update(FAST=255, log=messages.append, stop=Flag(lambda: c.n >= 9))
g['monitor']()
assert not events
assert any('Observation only' in msg for msg in messages)
assert [msg for msg in messages if msg.startswith('Observed thread')] == [
    'Observed thread 100 with mask 0x30 (process mask 0xff).'
]
