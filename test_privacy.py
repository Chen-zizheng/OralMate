"""Windows desktop smoke test: sample one pixel in two overlapping test swatches."""
import ctypes as c
from ctypes import wintypes as w
import time,tkinter as tk
from display_privacy import set_capture_exclusion
u=c.windll.user32
g=c.windll.gdi32
u.SetProcessDPIAware()
H=w.HANDLE
def api(lib,name,restype,*types):
    f=getattr(lib,name)
    f.argtypes=types
    f.restype=restype
    return f
getdc=api(u,'GetDC',H,H)
release=api(u,'ReleaseDC',c.c_int,H,H)
create=api(g,'CreateCompatibleDC',H,H)
bmp=api(g,'CreateCompatibleBitmap',H,H,c.c_int,c.c_int)
select=api(g,'SelectObject',H,H,H)
bitblt=api(g,'BitBlt',w.BOOL,H,c.c_int,c.c_int,c.c_int,c.c_int,H,c.c_int,c.c_int,w.DWORD)
pixel=api(g,'GetPixel',w.DWORD,H,c.c_int,c.c_int)
delbmp=api(g,'DeleteObject',w.BOOL,H)
deldc=api(g,'DeleteDC',w.BOOL,H)

def captured():
    source=getdc(None)
    mem=create(source)
    bm=bmp(source,1,1)
    old=select(mem,bm)
    try:
        assert bitblt(mem,0,0,1,1,source,95,95,0x40CC0020)
        return pixel(mem,0,0)
    finally:
        select(mem,old)
        delbmp(bm)
        deldc(mem)
        release(None,source)

base=tk.Tk()
try:
    base.overrideredirect(True)
    base.geometry('140x140+25+25')
    base.configure(bg='#126588')
    base.attributes('-topmost',True)
    base.update()
    top=tk.Toplevel(base)
    top.overrideredirect(True)
    top.geometry('96x96+47+47')
    top.attributes('-topmost',True)
    top.configure(bg='#ab5822')
    top.lift()
    base.update()
    for flag in (False,True,False):
        affinity=set_capture_exclusion(top,flag)
        base.update()
        time.sleep(.25)
        c.windll.dwmapi.DwmFlush()
        result=captured()
        target=0x886512 if flag else 0x2258ab
        print('excluded',flag,'affinity',affinity,'mapped',top.winfo_viewable(),'expected layer:',result==target)
        assert top.winfo_viewable() and result==target
finally:
    base.destroy()
