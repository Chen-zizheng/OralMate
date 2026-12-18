"""Stop button regressions. Use synthetic frames, no access to playback devices."""
import tkinter as tk
from unittest.mock import patch
import threading
import time
import numpy as np
import listen
import oralmate

Q='First off, why is unit testing considered a critical practice in software development?'
class AI:
    def start(self):
        return 'test'
    def close(self):
        pass
    def reply(self,q,previous='',partial=False):
        if partial:
            yield '为什么单元测试很重要？'
        else:
            if q==Q:
                started.set()
                allow.wait(5)
            yield 'It catches bugs early. | 提早发现问题。'

def capture(device,stop,submit,meter,opened):
    p=listen.Phrases(submit)
    opened()
    speech=listen.sample()
    for i in range(frames):
        p.feed(speech[i*1600:(i+1)*1600])
    if natural:
        for _ in range(12):
            p.feed(np.zeros(1600,dtype='float32'))
    fed.set()
    stop.wait(6)
    if hasattr(p,'finish'):
        p.finish()

def wait(check,timeout=2):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        root.update()
        if check():
            return
        time.sleep(.01)
    raise AssertionError((app.status['text'],app.reading.value,len(app.history)))

started=threading.Event()
allow=threading.Event()
fed=threading.Event()
root=tk.Tk()
root.withdraw()
with patch.object(oralmate,'LocalAI',AI), patch.object(listen,'devices',return_value=['fake']), \
     patch.object(listen,'capture',capture),patch.object(listen,'Recognizer') as asr, \
     patch.object(oralmate.winsound,'PlaySound'):
    asr.return_value.decode.return_value=Q
    app=oralmate.App(root)
    app.use_course.set(False)
    try:
        wait(lambda:app.ready)
        for frames,natural,action in [(34,False,'partial'),(15,False,'short'),(36,True,'generating'),(36,True,'clear'),(34,False,'manual')]:
            app.clear()
            started.clear()
            allow.clear()
            fed.clear()
            app.toggle.invoke()
            wait(fed.is_set)
            if natural:
                wait(started.is_set)
            elif frames>=30:
                wait(lambda:'单元测试' in app.boxes[1].get('1.0','end'))
            if action=='manual':
                app.entry.delete(0,'end')
                app.ask.invoke()
            else:
                app.toggle.invoke()
            if action=='clear':
                app.clear()
            allow.set()
            if action=='clear':
                for _ in range(30):
                    root.update()
                    time.sleep(.01)
                assert not app.history and not app.context and not app.entry.get()
            else:
                wait(lambda:len(app.history)==1 and app.stop is None)
                assert app.history[0][0]==Q and app.history[0][2].startswith('It catches')
                assert app.entry.get()==Q
            print('PASS',action)
    finally:
        allow.set()
        app.close()
