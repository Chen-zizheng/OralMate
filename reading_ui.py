"""In-window English answer panel with switchable Mandarin reading aids."""
import re
import tkinter as tk
from tkinter import font,ttk
from reading import hint

BG='#1a283b'
EN='#62e5bc'
ZH='#c7d7ef'
MUTE='#aec1d9'
MODES=('逐词','整句','关闭')

class ReadingView(tk.Frame):
    def __init__(self,parent):
        super().__init__(parent,bg=BG)
        self.mode='逐词'
        self.value=''
        self.pending=None
        self.content_height=0
        self.en=font.Font(family='Segoe UI',size=-21)
        self.zh=font.Font(family='Microsoft YaHei UI',size=-14)
        head=tk.Frame(self,bg=BG)
        head.pack(fill='x',padx=10,pady=(4,0))
        tk.Label(head,text='简单英语',fg=EN,bg=BG,font=('Microsoft YaHei UI',-14,'bold')).pack(side='left')
        tk.Label(head,text='  /  汉字近似音',fg=MUTE,bg=BG,font=('Microsoft YaHei UI',-13)).pack(side='left')
        self.controls={}
        for name in reversed(MODES):
            b=tk.Button(head,text=name,command=lambda m=name:self.choose(m),cursor='hand2',
                        relief='flat',bd=0,padx=10,pady=2,font=('Microsoft YaHei UI',-13),
                        activebackground='#a6efd8',activeforeground=BG)
            self.controls[name]=b
            b.pack(side='right',padx=(4,0))
        self.copy_btn=tk.Button(head,text='复制英文',fg=MUTE,bg=BG,command=self.copy_text,
                                relief='flat',bd=0,cursor='hand2',font=('Microsoft YaHei UI',-13))
        self.copy_btn.pack(side='right',padx=4)
        self.canvas=tk.Canvas(self,height=1,width=1,highlightthickness=0,bg=BG)
        self.plain=tk.Text(self,height=1,width=1,wrap='word',fg=EN,bg=BG,font=self.en,relief='flat',
                           padx=10,pady=3,highlightthickness=0,state='disabled')
        self.scroll=ttk.Scrollbar(self,orient='vertical',command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.plain.configure(yscrollcommand=self.scroll.set)
        self.scroll.pack(side='right',fill='y',pady=4)
        self.canvas.bind('<Configure>',lambda _:self.schedule())
        self.canvas.bind('<MouseWheel>',self.wheel)
        self.choose(self.mode)

    def wheel(self,e):
        if self.content_height>self.canvas.winfo_height():
            self.canvas.yview_scroll(-1 if e.delta>0 else 1,'units')
        return 'break'

    def copy_text(self):
        if self.value:
            self.clipboard_clear()
            self.clipboard_append(self.value)
            self.copy_btn.configure(text='已复制')
            self.after(1200,lambda:self.copy_btn.configure(text='复制英文'))

    def choose(self,mode):
        self.mode=mode
        for key,b in self.controls.items():
            b.configure(bg=EN if key==mode else '#2a405a',fg=BG if key==mode else ZH)
        self.show(self.value,True)

    def show(self,value,force=False):
        if not force and value==self.value:
            return
        reset=force or not self.value or not value.startswith(self.value)
        self.value=value
        annotated=self.mode!='关闭' and re.search('[a-zA-Z]',value) and not re.search('[\u4e00-\u9fff]',value)
        view=self.canvas if annotated else self.plain
        if not view.winfo_manager():
            (self.plain if annotated else self.canvas).pack_forget()
            view.pack(fill='both',expand=True,pady=(1,3))
            self.scroll.configure(command=view.yview)
        if annotated:
            if reset:
                self.canvas.yview_moveto(0)
            self.schedule()
        else:
            self.canvas.delete('all')
            self.plain.configure(state='normal')
            self.plain.delete('1.0','end')
            self.plain.insert('1.0',value)
            self.plain.configure(state='disabled')
            if reset:
                self.plain.yview_moveto(0)

    def schedule(self):
        if self.pending is None:
            self.pending=self.after_idle(self.paint)

    def paint(self):
        self.pending=None
        cv=self.canvas
        if not cv.winfo_manager() or cv.winfo_width()<40:
            return
        cv.delete('all')
        width=cv.winfo_width()-24
        top=4
        gap=14
        height=self.en.metrics('linespace')+self.zh.metrics('linespace')+7
        def put(x,y,text,face,color,anchor='nw',limit=0):
            return cv.create_text(x,y,text=text,font=face,fill=color,anchor=anchor,width=limit,justify='left')
        for paragraph in self.value.splitlines():
            if self.mode=='整句':
                for sentence in re.split(r'(?<=[.!?])\s+',paragraph.strip()):
                    if not sentence:
                        continue
                    a=put(11,top,sentence,self.en,EN,limit=width)
                    small='  '.join(hint(token)+('。' if token.endswith('.') else '，' if token.endswith(',') else '')
                                    for token in sentence.split())
                    b=put(11,cv.bbox(a)[3]+1,small,self.zh,ZH,limit=width)
                    top=cv.bbox(b)[3]+10
            else:
                x=11
                for word in paragraph.split():
                    small=hint(word)
                    span=max(self.en.measure(word),self.zh.measure(small))+2
                    if x>11 and x+span>width+11:
                        top+=height
                        x=11
                    if span>width:
                        a=put(11,top,word,self.en,EN,limit=width)
                        b=put(11,cv.bbox(a)[3],small,self.zh,ZH,limit=width)
                        top=cv.bbox(b)[3]+7
                        continue
                    center=x+span//2
                    put(center,top,word,self.en,EN,'n')
                    put(center,top+self.en.metrics('linespace'),small,self.zh,ZH,'n')
                    x+=span+gap
                if x>11:
                    top+=height
        self.content_height=top
        cv.configure(scrollregion=(0,0,width+22,max(top,cv.winfo_height())),yscrollincrement=18)
