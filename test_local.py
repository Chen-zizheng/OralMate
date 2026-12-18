import tkinter as tk
from oralmate import App
import time,sys
import numpy as np
start=time.monotonic()
root=tk.Tk()
root.withdraw()
app=App(root)
app.use_course.set(False)
def wait(check,limit=110):
    prev=''
    t=time.monotonic()
    while not check():
        root.update()
        s=app.status['text']
        if s!=prev:
            print(round(time.monotonic()-start,2),s,flush=True)
            prev=s
        if '失败' in s or time.monotonic()-t>limit:
            raise RuntimeError(s)
        time.sleep(.025)
try:
    wait(lambda:app.ready)
    print(app.device.get(),flush=True)
    app.demo.invoke()
    wait(lambda:len(app.history)==1)
    print(app.history[0],flush=True)
    assert 'unit testing' in app.history[0][0].lower() and '单元测试' in app.history[0][1]
    app.entry.delete(0,'end')
    app.entry.insert(0,"Which one is usually faster and why?")
    app.ask.invoke()
    wait(lambda:len(app.history)==2)
    print(app.history[0],flush=True)
    assert 'unit' in app.history[0][2].lower()
    app.past.current(1)
    app.recall(None)
    assert app.entry.get()==app.history[1][0]
    app.clear()
    assert not app.history and not app.context
    import listen
    stream=np.concatenate([np.zeros(8000,dtype='float32'),listen.sample(),np.zeros(24000,dtype='float32')])
    seen=[]
    def on_phrase(uid,data,final):
        print('phrase',uid,len(data),final,flush=True)
        seen.append(final)
        app.submit(app.epoch,uid,data,final,True)
    p=listen.Phrases(on_phrase)
    for i in range(0,len(stream)-1599,1600):
        p.feed(stream[i:i+1600])
        root.update()
        time.sleep(.1)
    wait(lambda:len(app.history)==1)
    print(app.history[0],flush=True)
    assert False in seen and seen.count(True)==1
    print('PASS',flush=True)
finally:
    app.close()
