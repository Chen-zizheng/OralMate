"""Verify live fallback, including unsupported answers returned by the local model."""
import time
import tkinter as tk
from unittest.mock import patch
import listen
import oralmate

calls = []
class AI:
    def start(self):
        return 'test'
    def close(self):
        pass
    def reply(self, q, previous='', partial=False):
        if q != 'Hello.':
            calls.append(('translate' if partial else 'general',q,previous))
        if partial:
            yield '问题译文'
        else:
            yield 'A short'
            yield 'A short answer. | 要点'
    def lecture(self, q, notes, previous='', topic=''):
        calls.append(('slides',q,previous))
        yield 'NONE'

def capture(device, stop, submit, meter, opened):
    opened()
    submit(1,'How long is a Daily Scrum?',True)
    stop.wait(10)

def wait(check):
    end = time.monotonic()+5
    while time.monotonic() < end:
        root.update()
        if check():
            return
        time.sleep(.01)
    raise AssertionError(app.status['text'])

root=tk.Tk()
root.withdraw()
with patch.object(oralmate,'LocalAI',AI), patch.object(listen,'devices',return_value=['test']), \
     patch.object(listen,'Recognizer'), patch.object(listen,'capture',capture), \
     patch.object(oralmate.winsound,'PlaySound'):
    app=oralmate.App(root)
    try:
        wait(lambda:app.ready)
        app.toggle.invoke()
        wait(lambda:len(app.history)==1)
        assert [x[0] for x in calls]==['translate','slides','general']
        assert app.history[0][1:]==['问题译文','A short answer.','要点',(),'extension']
        assert app.listening() and not app.sources
        calls.clear()
        app.submit(app.epoch,2,'Which one is usually faster and why?',True,True)
        wait(lambda:len(app.history)==2)
        assert [x[0] for x in calls]==['translate','general']
        assert calls[-1][2]=='How long is a Daily Scrum?\nA short answer.'
        assert app.listening() and app.source_mode=='extension'
        calls.clear()
        app.course=None
        app.submit(app.epoch,3,'Can you explain it?',True,True)
        wait(lambda:len(app.history)==3)
        assert app.listening() and app.source_mode=='unavailable'
        assert [x[0] for x in calls]==['translate','general']
        app.general.invoke()
        wait(lambda:len(app.history)==4)
        assert app.source_mode=='general' and app.use_course.get()
        print('PASS automatic fallback, no repeat translation, continuous listening, context, unavailable index and manual override')
    finally:
        app.close()
