"""Apply Windows display affinity only to this application's own Tk top-level."""
import ctypes as ct
from ctypes import wintypes as wt
import sys
import tkinter as tk

EXCLUDE = 0x11
GA_ROOT = 2
user = ct.WinDLL('user32', use_last_error=True)
user.GetAncestor.argtypes = [wt.HWND, wt.UINT]
user.GetAncestor.restype = wt.HWND
user.SetWindowDisplayAffinity.argtypes = [wt.HWND, wt.DWORD]
user.SetWindowDisplayAffinity.restype = wt.BOOL
user.GetWindowDisplayAffinity.argtypes = [wt.HWND, ct.POINTER(wt.DWORD)]
user.GetWindowDisplayAffinity.restype = wt.BOOL

def set_capture_exclusion(window, enabled):
    if enabled and sys.getwindowsversion().build < 19041:
        raise OSError('需要 Windows 10 2004 或更新版本')
    hwnd = user.GetAncestor(window.winfo_id(), GA_ROOT)
    if not hwnd:
        raise OSError('窗口尚未加载')
    wanted = EXCLUDE if enabled else 0
    actual = wt.DWORD()
    if not user.SetWindowDisplayAffinity(hwnd, wanted):
        raise ct.WinError(ct.get_last_error())
    if not user.GetWindowDisplayAffinity(hwnd, ct.byref(actual)):
        raise ct.WinError(ct.get_last_error())
    if actual.value != wanted:
        raise OSError('Windows 未确认设置')
    return actual.value

class InlineChoice(tk.Button):
    """Keep the device and history lists inside the protected window."""
    def __init__(self,parent,**opts):
        self.items=[]
        self.index=-1
        self.value=''
        self.panel=None
        super().__init__(parent,command=self.open,anchor='w',bg='#293d55',fg='#f2f6ff',
                         activebackground='#395472',activeforeground='white',
                         disabledforeground='#afc0d8',bd=0,relief='flat',padx=8,**opts)
        self.bind('<Down>',lambda _:self.open())

    def set_items(self,items):
        self.dismiss()
        self.items=list(items)
        self.index=-1

    def get(self):
        return self.value

    def set(self,value):
        self.value=value
        self.index=self.items.index(value) if value in self.items else -1
        self.configure(text='▾  '+value)

    def current(self,index=None):
        if index is not None:
            self.set(self.items[index])
        return self.index

    def dismiss(self,event=None):
        if self.panel is not None:
            self.panel.destroy()
            self.panel=None

    def open(self):
        if not self.items or str(self['state'])=='disabled':
            return
        if self.panel is not None:
            self.dismiss()
            return
        root=self.winfo_toplevel()
        y=self.winfo_rooty()-root.winfo_rooty()
        upward=y>root.winfo_height()/2
        y=y-2 if upward else y+self.winfo_height()+2
        self.panel=panel=tk.Frame(root,bg='#8ecbff',padx=1,pady=1)
        panel.place(x=16,y=y,relwidth=1,width=-32,anchor='sw' if upward else 'nw')
        panel.lift()
        scroll=tk.Scrollbar(panel)
        box=tk.Listbox(panel,font=('Microsoft YaHei UI',-15),bg='#1a283b',fg='white',
            selectbackground='#376692',selectforeground='white',borderwidth=0,
            height=min(8,len(self.items)),exportselection=False,yscrollcommand=scroll.set)
        scroll.configure(command=box.yview)
        scroll.pack(side='right',fill='y')
        box.pack(fill='both',expand=True)
        box.insert('end',*self.items)
        box.selection_set(max(0,self.index))
        box.see(max(0,self.index))
        def pick(event):
            indices=box.curselection()
            if indices:
                self.current(indices[0])
                self.dismiss()
                self.event_generate('<<ComboboxSelected>>')
        box.bind('<ButtonRelease-1>',pick)
        box.bind('<Return>',pick)
        box.bind('<Escape>',self.dismiss)
        box.bind('<FocusOut>',self.dismiss)
        box.focus_set()
        def outside(event):
            if self.panel is not None and event.widget!=self and not str(event.widget).startswith(str(panel)+'.'):
                self.dismiss()
        def cleanup(event):
            if event.widget==panel:
                root.unbind('<ButtonPress-1>',binding)
        binding=root.bind('<ButtonPress-1>',outside,add='+')
        panel.bind('<Destroy>',cleanup)
