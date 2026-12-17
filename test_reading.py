from unittest.mock import patch
import tkinter as tk
import oralmate
from reading import hint,lexicon

assert len(lexicon())==124911
assert [hint(t) for t in 'We can fix it.'.split()]==['威','肯','菲克斯','伊特']
assert hint('C++') and hint('API') and hint('Qzxqp')=='—'
example='Unit testing helps us find bugs early. We can fix them quickly.'
root=tk.Tk()
with patch.object(oralmate,'thread'):
    app=oralmate.App(root)
    root.attributes('-alpha',0)
    root.geometry('710x800+20+20')
    root.update()
    view=app.reading
    try:
        for size in ('710x800','565x620','1250x900'):
            root.geometry(size)
            root.update()
            for name in ('逐词','整句','关闭'):
                view.controls[name].invoke()
                app.render(['Q','例句',example,'中文要点'])
                root.update()
                cv=view.canvas
                if name=='关闭':
                    assert view.plain.get('1.0','end-1c')==example
                    continue
                ids=cv.find_all()
                print(size,name,cv.winfo_width(),cv.winfo_height(),view.content_height,len(ids))
                assert cv.winfo_height()>=60
                assert len(ids)==(len(example.split())*2 if name=='逐词' else 4)
                for en,zh in zip(ids[::2],ids[1::2]):
                    assert cv.coords(en)[0]==cv.coords(zh)[0]
                    assert cv.bbox(en)[3]<=cv.bbox(zh)[1]+1
                    assert 0<=cv.bbox(en)[0] and cv.bbox(en)[2]<cv.winfo_width()
                    assert 0<=cv.bbox(zh)[0] and cv.bbox(zh)[2]<cv.winfo_width()
                if size=='710x800':
                    assert view.content_height<=cv.winfo_height()
        view.choose('逐词')
        view.show(example*12)
        root.update()
        assert view.content_height>view.canvas.winfo_height()
        app.clear()
        root.update()
        assert not cv.find_all() and not view.value
        print('PASS')
    finally:
        app.close()
