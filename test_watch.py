import runpy,os
d=runpy.run_path('Watch.py')
assert d['scan']((os.getpid(),0)) is None
g=d['monitor'].__globals__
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
 return ((100,1 if t<15 else 2,100),int(1e7*.8*(t-min(2,max(0,t-25)))))
g.update(game=lambda:(1,c.n//10),active=lambda s:False,scan=sample,apply=lambda s,k: events.append(c.n) or True,time=c,stop=Flag(lambda:c.n>=50),pause=Flag(lambda:33<=c.n<34),log=print)
g['monitor']()
print(events)
assert events==[6,46]
