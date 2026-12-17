from pathlib import Path
import os, sys, threading, queue, ctypes, re, winsound
from collections import deque
import tkinter as tk
from tkinter import ttk
from local_ai import LocalAI
from display_privacy import InlineChoice, set_capture_exclusion
from reading_ui import ReadingView

if sys.stderr is None:
    sys.stderr = open(os.devnull, 'w')
if sys.stdout is None:
    sys.stdout = open(os.devnull, 'w')

BASE = Path(__file__).resolve().parent
os.environ['HF_HUB_OFFLINE']='1'
os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
BG='#101926'
PANEL='#1a283b'
FG='#f2f6ff'
MUTED='#afc0d8'
MINT='#62e5bc'
SKY='#8ecbff'
AMBER='#ffcc85'
def thread(fn):
    threading.Thread(target=fn,daemon=True).start()

def split_reply(s):
    en, _, cn=s.partition('|')
    if not cn and '\n' in en:
        pair=re.split(r'\n+(?=\s*[\u4e00-\u9fff])',en,maxsplit=1)
        if len(pair)==2:
            en,cn=pair
    return en.strip(),cn.strip()

class App:
    def __init__(self,root):
        self.root=root
        self.ai=LocalAI()
        self.events=queue.Queue()
        self.jobs=queue.Queue()
        self.stop=None
        self.epoch=0
        self.last={}
        self.history=deque(maxlen=20)
        self.ready=False
        self.context=''
        self.current=''
        self.engine=''
        self.busy=False
        self.closed=False
        root.title('听答  /  Software Technology')
        if (BASE/'oral.ico').is_file():
            root.iconbitmap(str(BASE/'oral.ico'))
        root.configure(bg=BG)
        sw,sh=root.winfo_screenwidth(),root.winfo_screenheight()
        width,height=min(710,sw-40),min(800,sh-85)
        root.geometry(f'{width}x{height}+{max(0,sw-width-48)}+28')
        root.minsize(565,620)
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.private=tk.BooleanVar(value=True)
        self.pin=tk.BooleanVar(value=True)
        self.link=tk.BooleanVar(value=True)
        root.attributes('-topmost',True)
        top=self.row(12)
        self.label(top,'听答',23,FG,True).pack(side='left')
        self.label(top,'  /   软件技术 · 英语口试',15,MUTED).pack(side='left')
        self.check(top,'置顶',self.pin,lambda: root.attributes('-topmost',self.pin.get()))
        self.check(top,'关联上一题',self.link,lambda:None)
        self.check(top,'共享时隐藏',self.private,self.apply_privacy)
        self.privacy_status=self.label(self.row(1),'正在检查窗口共享设置…',13,AMBER)
        self.privacy_status.pack(anchor='w')
        root.bind('<Map>',self.on_map,add='+')
        self.apply_privacy()
        bar=self.row(9)
        self.toggle=self.btn(bar,'开始听译',self.listen,True)
        self.toggle.pack(side='left')
        self.refresh=self.btn(bar,'刷新',self.load_devices)
        self.refresh.pack(side='right')
        self.device=InlineChoice(bar,font=('Microsoft YaHei UI',-14))
        self.device.pack(side='left',padx=9,fill='x',expand=True,ipady=4)
        line=self.row(7)
        self.level=ttk.Progressbar(line,length=82,maximum=100)
        self.level.pack(side='right',padx=2)
        self.status=self.label(line,'正在启动本地模型，尚未收音…',14,AMBER)
        self.status.pack(side='left',fill='x',expand=True)
        self.label(self.row(3),'只听所选设备的播放声，含其他应用  ·  不开麦，不保存音频',13,MUTED).pack(anchor='w')
        dock=tk.Frame(root,bg=BG)
        dock.pack(side='bottom',fill='x',padx=16,pady=(8,12))
        self.label(dock,'没听清时  /  Could you repeat the last part a little more slowly?',15,AMBER).pack(anchor='w',pady=(0,5))
        self.label(dock,'可改写原话，按 Enter 生成答复。输入框留空时使用上方原话。',13,MUTED).pack(anchor='w')
        line=tk.Frame(dock,bg=BG)
        line.pack(fill='x',pady=(4,7))
        self.ask=self.btn(line,'生成答复',self.manual,True)
        self.ask.pack(side='right',padx=(8,0))
        self.entry=tk.Entry(line,font=('Segoe UI',-17),fg=FG,bg=PANEL,insertbackground=FG,relief='flat')
        self.entry.pack(side='left',expand=True,fill='x',ipady=6)
        self.entry.bind('<Return>',lambda e:self.manual())
        line=tk.Frame(dock,bg=BG)
        line.pack(fill='x')
        self.demo=self.btn(line,'模拟一题',self.practice)
        self.demo.pack(side='left')
        self.btn(line,'清空',self.clear).pack(side='right')
        self.past=InlineChoice(line,font=('Microsoft YaHei UI',-14))
        self.past.pack(side='left',fill='x',expand=True,padx=9,ipady=4)
        self.past.set('本次记录  ·  仅在内存保留最近 20 题')
        self.past.bind('<<ComboboxSelected>>',self.recall)
        self.cards=tk.Frame(root,bg=BG)
        self.cards.pack(fill='both',expand=True,padx=16,pady=(4,0))
        self.cards.columnconfigure(0,weight=1)
        self.boxes=[]
        for i,(name,col,font,size,w) in enumerate([
            ('原话  /  EN',MUTED,'Segoe UI',17,2),('中文翻译',SKY,'Microsoft YaHei UI',17,2),
            ('简单英语  /  SPEAK',MINT,'Segoe UI',21,11),('中文要点',AMBER,'Microsoft YaHei UI',16,1)]):
            self.cards.rowconfigure(i,weight=w,minsize=128 if i==2 else 0)
            f=tk.Frame(self.cards,bg=PANEL)
            f.grid(row=i,column=0,sticky='nsew',pady=(5,0))
            if i==2:
                self.reading=ReadingView(f)
                self.reading.pack(fill='both',expand=True)
                self.boxes.append(self.reading)
                continue
            self.label(f,name,13,col,True,PANEL).pack(anchor='w',padx=11,pady=(4,0))
            box=tk.Text(f,height=1,width=1,wrap='word' if i in (0,2) else 'char',
                        fg=FG if i!=2 else MINT,bg=PANEL,font=(font,size*-1),
                        relief='flat',highlightthickness=0,padx=10,pady=2,state='disabled')
            box.pack(fill='both',expand=True,pady=(0,3))
            self.boxes.append(box)
        self.render(('就绪后，点「模拟一题」试用。','听译时，长句会先显示临时译文。',
                     '老师停顿后，先用一句简单英语回答，再补充理由或例子。','请核对术语和事实，用自己的话回答。'))
        self.controls()
        self.root.after(50,self.drain)
        thread(self.worker)

    def on_map(self,event):
        if event.widget==self.root:
            self.apply_privacy()

    def apply_privacy(self):
        try:
            enabled=set_capture_exclusion(self.root,self.private.get())
        except OSError as exc:
            self.privacy_status.configure(text='共享设置未确认，窗口可能可见  ·  '+str(exc)[:38],fg='#ff9898')
            return
        if enabled:
            self.privacy_status.configure(text='Windows 已设置排除捕获  ·  请从观看端确认直播效果',fg=MINT)
        else:
            self.privacy_status.configure(text='共享隐藏已关闭  ·  观众可能看到听答窗口',fg=AMBER)

    def row(self,gap):
        f=tk.Frame(self.root,bg=BG)
        f.pack(fill='x',padx=16,pady=(gap,0))
        return f

    def label(self,parent,text,size,color,bold=False,bg=BG):
        return tk.Label(parent,text=text,fg=color,bg=bg,anchor='w',
                  font=('Microsoft YaHei UI',-size,'bold' if bold else 'normal'))

    def btn(self,parent,text,func,accent=False):
        return tk.Button(parent,text=text,command=func,cursor='hand2',relief='flat',bd=0,padx=13,pady=6,
                   font=('Microsoft YaHei UI',-15,'bold'),bg=MINT if accent else '#2a405a',
                   fg=BG if accent else FG,activebackground=SKY,activeforeground=BG)

    def check(self,parent,text,var,cmd):
        tk.Checkbutton(parent,text=text,variable=var,command=cmd,bg=BG,fg=MUTED,selectcolor=PANEL,
            activebackground=BG,activeforeground=FG,font=('Microsoft YaHei UI',-14)).pack(side='right',padx=3)

    def note(self,msg,color=MUTED):
        self.status.configure(text=msg,fg=color)

    def render(self,items):
        for box,s in zip(self.boxes,items):
            if box is self.reading:
                box.show(s)
                continue
            if box.get('1.0','end-1c')!=s:
                box.configure(state='normal')
                box.delete('1.0','end')
                box.insert('1.0',s)
                box.configure(state='disabled')

    def controls(self):
        active=self.stop is not None
        stopping=active and self.stop.is_set()
        self.toggle.configure(text='正在停止' if stopping else '停止听译' if active else '开始听译',
                    state='normal' if self.ready and not stopping and (active or self.device.get()) else 'disabled',
                    bg=AMBER if active else MINT)
        self.device.configure(state='disabled' if active else 'normal')
        self.refresh.configure(state='normal' if self.ready and not active else 'disabled')
        self.demo.configure(text='播放试音' if active else '模拟一题',
                            state='normal' if self.ready and not stopping else 'disabled')
        self.ask.configure(state='normal' if self.ready else 'disabled')

    def load_devices(self):
        try:
            rows=self.audio.devices()
        except Exception:
            rows=[]
        self.device.set_items(rows)
        self.device.set(rows[0] if rows else '')
        self.controls()
        if not rows:
            self.note('未找到播放设备，请连接耳机后刷新。仍可手动输入。',AMBER)
        else:
            self.idle()

    def idle(self):
        if self.last:
            self.note(('● 听译中  ·  ' if self.listening() else '已停收音  ·  ')+'正在处理已听到的问题…',SKY)
            return
        self.busy=False
        self.note(('● 听译中  ·  等待下一句话' if self.stop else '已就绪  ·  未收音')+'   /   本地 '+self.engine,MINT)

    def listening(self):
        return self.stop is not None and not self.stop.is_set()

    def invalidate(self):
        self.epoch+=1
        self.last.clear()
        if self.stop:
            self.stop.set()
            self.stop=None
            winsound.PlaySound(None,0)
        self.level['value']=0
        self.controls()

    def clear(self):
        self.invalidate()
        self.context=self.current=''
        self.history.clear()
        self.past.set_items([])
        self.past.set('本次记录已清空')
        self.entry.delete(0,'end')
        self.render(['']*4)
        if self.ready:
            self.idle()

    def recall(self,event):
        i=self.past.current()
        if 0<=i<len(self.history):
            self.invalidate()
            values=self.history[i]
            self.render(values)
            self.edit(values[0])
            self.context=values[0]+'\n'+values[2]
            self.note('回看中  ·  已停止收音，点开始听译可继续',AMBER)

    def edit(self,q):
        self.current=q
        self.entry.delete(0,'end')
        self.entry.insert(0,q)
        self.entry.xview_moveto(0)

    def manual(self):
        q=self.entry.get().strip() or self.current
        if not self.ready:
            return
        if not q:
            self.note('请先输入问题，或等英文原话出现后再点「生成答复」',AMBER)
            return
        self.invalidate()
        self.edit(q)
        self.note('手动答题中  ·  已停止收音',AMBER)
        self.submit(self.epoch,0,q,True,self.link.get())

    def practice(self):
        if self.stop:
            try:
                winsound.PlaySound(str(BASE/'example.wav'),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
                self.note('● 听译中  ·  通过 Windows 默认设备播放样题，请看音量条',MINT)
            except RuntimeError:
                self.note('● 听译中  ·  无法播放，请检查默认设备',AMBER)
            return
        self.invalidate()
        self.context=''
        self.note('正在识别内置英语样题  ·  未收音',AMBER)
        self.submit(self.epoch,0,self.audio.sample(),True,False)

    def listen(self):
        if self.stop:
            # Stop the device only. Final recognition and replies still belong to this session.
            self.stop.set()
            winsound.PlaySound(None,0)
            self.level['value']=0
            self.controls()
            self.note('已停收音  ·  正在处理最后一句…',SKY)
            return
        e=self.epoch
        self.stop=stop=threading.Event()
        device=self.device.get()
        self.controls()
        self.note('正在连接播放设备…')
        def run():
            error=''
            try:
                self.audio.capture(device,stop,
                    lambda uid,a,final:self.events.put((e,'speech',((stop,uid),a,final))),
                    lambda x:self.events.put((e,'level',x)),
                    lambda:self.events.put((e,'open',None)))
            except Exception as exc:
                error=str(exc)
            finally:
                self.events.put((e,'stopped',error))
        thread(run)

    def submit(self,e,uid,data,final,link):
        key=(e,uid)
        token=object()
        self.last[key]=token
        self.jobs.put((key,token,data,final,link))

    def worker(self):
        try:
            import listen
            self.audio=listen
            model=listen.Recognizer()
            engine=self.ai.start()
            self.events.put((None,'loading','正在预热英语回答和中文翻译…'))
            for part in (True,False):
                for _ in self.ai.reply('Hello.',partial=part):
                    if self.closed:
                        return
            self.events.put((None,'ready',engine))
        except Exception as exc:
            self.events.put((None,'error','启动失败，请重开  '+str(exc)[:65]))
            self.ai.close()
            return
        while not self.closed:
            key,token,data,final,link=self.jobs.get()
            e,uid=key
            def valid():
                return not self.closed and self.last.get(key) is token and self.epoch==e
            def emit(kind,value):
                if valid():
                    self.events.put((e,kind,(key,token,value)))
            if not valid():
                continue
            try:
                previous=self.context if link else ''
                emit('state','正在识别英语…' if final else '正在识别长句…')
                q=data if isinstance(data,str) else model.decode(data)
                if not valid():
                    continue
                if not q:
                    emit('skip','未辨认出清晰英语')
                    continue
                emit('question',q)
                values=[q,'','正在准备答复…' if final else '临时字幕，等停顿后自动回答。也可以点「停止听译」立即收尾。','']
                emit('view',values.copy())
                emit('state','正在翻译…' if final else '临时字幕  ·  持续听译中')
                for s in self.ai.reply(q,partial=True):
                    if not valid():
                        break
                    values[1]=s.strip()
                    emit('view',values.copy())
                if final and valid():
                    emit('state','正在生成英文参考答复…')
                    values[2]=''
                    for s in self.ai.reply(q,previous):
                        if not valid():
                            break
                        values[2],values[3]=split_reply(s)
                        emit('view',values.copy())
                    if valid():
                        if not values[2].strip():
                            raise RuntimeError('没有收到英文答案')
                        self.context=q+'\n'+values[2]
                        emit('done',values)
            except Exception as exc:
                emit('skip','处理失败，请重试  '+str(exc)[:55])

    def drain(self):
        while not self.events.empty():
            e,kind,value=self.events.get()
            if e is not None and e!=self.epoch:
                continue
            if kind=='ready':
                self.engine=value
                self.ready=True
                self.load_devices()
            elif kind in ('error','loading'):
                self.note(value,AMBER)
            elif kind=='level':
                if self.listening():
                    self.level['value']=min(100,600*value**.65)
            elif kind=='open':
                if self.listening():
                    self.idle()
            elif kind=='stopped':
                self.stop=None
                self.level['value']=0
                self.controls()
                if value:
                    self.note('连接失败，请刷新设备  '+value[:48],AMBER)
                else:
                    self.idle()
            elif kind=='speech':
                self.submit(e,*value,self.link.get())
            else:
                key,token,val=value
                if self.last.get(key) is not token:
                    continue
                if kind=='state':
                    self.busy=True
                    self.note(('● 听译中  ·  ' if self.listening() else '未收音  ·  ')+val,SKY)
                elif kind=='question':
                    if self.entry.get().strip() in ('',self.current):
                        self.edit(val)
                    else:
                        self.current=val
                elif kind=='view':
                    self.render(val)
                elif kind=='skip':
                    self.last.pop(key,None)
                    self.note(('● 听译中  ·  ' if self.listening() else '未收音  ·  ')+val,AMBER)
                    if self.reading.value.startswith(('临时字幕','正在准备答复')):
                        self.render([self.boxes[i].get('1.0','end-1c') for i in (0,1)] +
                                    ['请核对原话，点「生成答复」重试。',''])
                elif kind=='done':
                    self.last.pop(key,None)
                    self.render(val)
                    if self.entry.get().strip() in ('',self.current):
                        self.edit(val[0])
                    self.history.appendleft(val)
                    self.past.set_items([f'{i+1}   {v[0][:70]}' for i,v in enumerate(self.history)])
                    self.past.current(0)
                    self.idle()
        if not self.closed:
            self.root.after(45,self.drain)

    def close(self):
        self.closed=True
        self.invalidate()
        self.ai.close()
        self.root.destroy()

if __name__=='__main__':
    ctypes.windll.user32.SetProcessDPIAware()
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateMutexW.restype=ctypes.c_void_p
    lock=kernel.CreateMutexW(None,False,'Local\\OralMateSoftwareTech')
    if lock and ctypes.get_last_error()==183:
        ctypes.windll.user32.MessageBoxW(None,'听答已经启动了，请在任务栏找「听答」。','听答',0x40)
        sys.exit()
    root=tk.Tk()
    app=App(root)
    try:
        root.mainloop()
    finally:
        app.ai.close()
