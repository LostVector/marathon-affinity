import ctypes as c, json, sys, time, pathlib, winreg, struct
k=c.WinDLL('kernel32',use_last_error=True)
k.OpenThread.restype=c.c_void_p
k.SetThreadAffinityMask.restype=c.c_size_t
state=pathlib.Path(__file__).with_name('Marathon-session.json')
def check(x):
 if not x:raise c.WinError(c.get_last_error())
 return x
def verify():
 with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
  if 'Z2 Extreme' not in winreg.QueryValueEx(key,'ProcessorNameString')[0]:raise ValueError('Requires Z2 Extreme')
 b=c.create_string_buffer(65536);n=c.c_uint()
 check(k.GetSystemCpuSetInformation(b,len(b),c.byref(n),None,0))
 i=0;fast=set()
 while i<n.value:
  size,kind=struct.unpack_from('II',b,i)
  if not size: raise ValueError('CPU topology unavailable')
  if kind==0 and b.raw[i+18]==1: fast.add(b.raw[i+14])
  i+=size
 if fast!=set(range(6)):raise ValueError('Unexpected fast core layout')
def read(h):
 a=(c.c_size_t*2)();t=(c.c_ulonglong*4)()
 check(k.GetThreadGroupAffinity(h,a))
 check(k.GetThreadTimes(h,*[c.byref(t,i*8) for i in range(4)]))
 return t[0],t[2]+t[3],a[0]
