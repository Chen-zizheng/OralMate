"""Offline checks for slide routing, limits, and optional end-to-end testing."""
from course import Course, parse_answer, supported_question, quoted_page
from local_ai import TOPIC_NAMES
import sys,time

def check_index():
    c=Course()
    assert len(c.pages)==313
    assert all(c.lookup(topic) for topic in TOPIC_NAMES)
    pair=c.lookup('pair programming')
    assert quoted_page('Answer | 结对编程 | Programmers work in pairs to develop the software',pair)==pair[0]
    assert quoted_page('Answer | 结对编程 | They take turns typing and reviewing code',pair) is None
    assert quoted_page('Answer | 结对编程 | 1',pair) is None
    checks=[
        ('What is the objective of unit testing?',1,[25]),
        ('What is the difference between unit testing and integration testing?',1,[25,26]),
        ('What are the fundamental activities of the software process?',1,[18]),
        ('What are the five stages of the waterfall model?',1,[23,24,25,26,27]),
        ('What are the four sectors of the spiral model?',1,[46,47,48,49]),
        ('What are the disadvantages of the waterfall model?',1,[29]),
        ('Compare functional and non-functional requirements.',2,[8,12]),
        ('What is a feasibility study?',3,[6]),
        ('What are the four main activities of software specification?',3,[6,7,8,9]),
        ('What is the agile manifesto?',4,[12]),
        ('Explain pair programming.',4,[34]),
        ('What are the components of Scrum?',5,[7]),
        ('How long is a Daily Scrum?',5,[26]),
        ('How many members should be in a Scrum team?',5,[11]),
        ('What three questions do we ask at a daily scrum?',5,[27]),
        ('Compare a sprint review and a sprint retrospective.',5,[29,30]),
        ('Who is responsible when AI writes code?',6,[16]),
        ('What is an LLM?',6,[5]),
        ('Explain prompt engineering for AI.',6,[10]),
        ('How is composition different from aggregation in UML?',7,[57,59]),
        ('What is an actor in UML?',7,[27]),
        ('What is a use case diagram?',7,[25]),
        ('How many diagram types are there in UML?',7,[15])]
    for q,chapter,pages in checks:
        actual=[(p.chapter,p.number) for p in c.lookup(q)]
        assert all((chapter,i) in actual for i in pages),(q,actual)
    assert c.lookup('How long does it last?','What is a sprint?')[0].number==21
    for q,prev in [('What is the capital of Italy?',''),('What is the salary of a Scrum Master?',''),
                  ('What is the difference between Scrum and Kanban?',''),
                  ('Which one is usually faster and why?',checks[1][0]),('What is polymorphism in Java?','')]:
        assert not supported_question(q,c.lookup(q,prev)),q
    pages=c.lookup('What is a Daily Scrum?')
    assert not parse_answer('It lasts 90 minutes. | 90分钟 | 1',pages)
    assert not parse_answer('NONE | 无 | NONE',pages)
    assert parse_answer('It lasts at most 15 minutes. | 最多15分钟 | 1',pages)
    print('PASS',len(checks),'routing cases, follow-up, unsupported questions & numbers',flush=True)

def check_live():
    import tkinter as tk
    from oralmate import App
    root=tk.Tk()
    root.withdraw()
    app=App(root)
    def wait(fn):
        t=time.monotonic()
        while not fn():
            root.update()
            assert '失败' not in app.status['text'] and time.monotonic()-t<110,app.status['text']
            time.sleep(.02)
    def ask(q='',button=None):
        n=len(app.history)
        if q:app.edit(q)
        (button or app.ask).invoke()
        wait(lambda:len(app.history)>n)
        v=app.history[0]
        print(v[0],v[2],v[3],app.source_note['text'],flush=True)
        return v
    try:
        wait(lambda:app.ready)
        assert app.use_course.get()
        demo=ask(button=app.demo)
        assert demo[5]=='slides' and len(demo[4])>=2
        fallback=ask('Which one is usually faster and why?')
        assert fallback[5]=='extension' and not fallback[4] and app.use_course.get()
        assert 'unit' in fallback[2].lower() and '通用回答' in app.source_note['text']
        hit=ask('What is the objective of unit testing?')
        assert hit[5]=='slides' and 'specification' in hit[2].lower()
        app.source_btn.invoke()
        assert app.source_panel is not None
        app.close_source()
        v=ask('How long is a daily Scrum?')
        assert v[5]=='slides' and ('15' in v[2] or 'fifteen' in v[2].lower())
        other=ask('What is the capital of Italy?')
        assert other[5]=='outside' and 'rome' in other[2].lower()
        app.past.current(1)
        app.recall(None)
        assert app.sources[0].number==26 and app.sources[0].chapter==5
        app.clear()
        para=ask('What happens when two developers share a keyboard?')
        assert para[5]=='slides' and (para[4][0].chapter,para[4][0].number)==(4,34)
        assert ask('How does TCP handle congestion?')[5]=='outside'
        assert ask('Can you hear me?')[5]=='uncertain'
        app.clear()
        assert not app.sources and not app.history
        print('PASS end-to-end',flush=True)
    finally:
        app.close()
if __name__=='__main__':
    check_index()
    if '--live' in sys.argv:
        check_live()
