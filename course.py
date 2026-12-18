"""Offline search of the local course, with lecture-specific section boundaries."""
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import math,re,json,unicodedata

DATA=Path(__file__).resolve().parent/'course-data'/'slides.json'
STOP=set("""i we us you your he she his the a an for to of in is are was were have has had their there at can could should would with by here does on do did many how when who which why where what give me please tell talk speak first second off example simple provide some examples between comparison different difference differ differences compared compare define definition defined explain describe main important consider considered critical practice according slides ppt professor know understand really briefly exactly more general much mean means meaning about into as any one ones another may list name kinds kind types type typical is most such common say used use using role roles responsibility responsibilities purpose objective goal objectives called make makes these those them that this its it they our than usually generally happen work works also long essential last all several and or vs versus both two three four five steps step stages stage advantages disadvantages key thing things point points detail details concept concepts elaborate now just regarding relate want very like""".split())
SYN={'scrums':'scrum','specifications':'specification','specs':'specification','spec':'specification','responsible':'responsibility',
     'benefit':'advantage','benefits':'advantage','pros':'advantage','cons':'disadvantage','drawback':'disadvantage','drawbacks':'disadvantage',
     'durations':'duration','length':'duration','minutes':'minute','members':'member','size':'member','people':'member',
     'tests':'test','testing':'test','tested':'test','validation':'validate','validating':'validate','developing':'development',
     'designing':'design','incrementally':'incremental','activities':'activity','developmental':'development','managing':'manage',
     'eliciting':'elicitation','collecting':'elicitation','gathering':'elicitation','analysing':'analysis','stories':'story',
     'programmers':'programmer','extreme':'extreme','programing':'programming','vary':'change','modelling':'modeling',
     'engineering':'engineering','organisation':'organization','organisational':'organization','organizational':'organization',
     'methodologies':'method','tools':'tool','processes':'process','phases':'phase','agents':'agent',
     'responsibility':'responsibility','accountable':'responsibility','accountability':'responsibility','developer':'developer',
     'approaches':'approach','manages':'manage','synchronise':'synchronize','techniques':'technique'}
def normal(s):
    s=unicodedata.normalize('NFKC',s).lower().replace('’',"'")
    for a,b in [('non functional','nonfunctional'),('non-functional','nonfunctional'),('nonfunctional','nonfunctional'),
                ('use-case','use case'),('stand-up','standup'),('stand up','standup'),('daily standup','daily scrum'),
                ('water fall','waterfall'),('scrum master','scrummaster'),('product owner','productowner'),
                ('sprint retro ','sprint retrospective '),('back log','backlog'),('scram','scrum'),
                ('large language models','llm'),('large language model','llm'),('artificial intelligence','ai'),
                ('unified modeling language','uml'),('pair programming','pairprogramming'),('extreme programming','xp'),
                ('test driven development','tdd'),('test-driven development','tdd'),('test first development','tdd'),
                ('software engineering','softwareengineering'),('software process','softwareprocess'),
                ('unit tests','unittest'),('unit testing','unittest'),('unit test','unittest'),
                ('单元测试','unittest'),('集成测试','integration test'),('每日站会','daily scrum'),('瀑布模型','waterfall model'),
                ('增量模型','incremental model'),('螺旋模型','spiral model'),('敏捷宣言','agile manifesto'),
                ('敏捷开发','agile development'),('结对编程','pairprogramming'),('非功能需求','nonfunctional requirements'),
                ('功能需求','functional requirements'),('类图','class diagram'),('用例图','use case diagram'),
                ('软件工程','softwareengineering'),('软件过程','softwareprocess')]:
        s=s.replace(a,b)
    return ' '.join(re.findall(r'[a-z0-9]+',s))

def words(s):
    for word in normal(s).split():
        if word in STOP or word in ('s','re','t','ll','d','m'):continue
        w=SYN.get(word,word)
        if w==word and w.endswith('s') and not w.endswith(('ss','is','us')) and len(w)>3:w=w[:-1]
        yield w

@dataclass(frozen=True)
class Page:
    chapter:int
    number:int
    text:str
    @property
    def label(self):
        return ('UML' if self.chapter==7 else f'第{self.chapter}章')+f' p.{self.number}'

# Page routing uses only headings and topics, never canned answers.
def anchors(q):
    def has(pattern):
        return bool(re.search(r'\b(?:'+pattern+r')\b',q))
    ids=[]
    def add(c,*nums):
        ids.extend((c,n) for n in nums)
    pros=has('advantage[s]?|benefits?|pros|strengths?')
    cons=has('disadvantages?|drawbacks?|cons|weaknesses?|limitations?|problems?')
    listing=has('stages?|steps?|phases?|sectors?|activities|four|five|parts|sequence')
    if has('waterfall'):
        if pros:add(1,28)
        if cons:add(1,29)
        if listing:add(1,23,24,25,26,27)
        elif not (pros or cons):add(1,22)
    if has('incremental'):
        if cons:add(1,34)
        if pros:add(1,33)
        if not (pros or cons):add(1,31,33)
    if has('reuse|reusability'):
        if listing:add(1,38,39,40,41)
        elif pros or cons:add(1,42)
        else:add(1,36,37)
    if has('spiral'):
        if listing:add(1,46,47,48,49)
        else:add(1,44,50)
    if has('unittest'):add(1,25)
    if has('integration|system test(?:s|ing)?') and has('unittest|test|testing|tests'):add(1,26)
    if has('generic|customized|customised|bespoke') and has('products?|software|generic'):add(1,11)
    if has('software crisis'):add(1,7)
    if has('softwareengineering') and has('history'):add(1,6,7,8)
    if has('softwareengineering') and not has('ai|llm|scrum|agile|history'):
        add(1,13 if has('why|need|needed|necessary') else 14)
    if has('softwareprocess') and not ids:
        if has('activities|fundamental|basic steps'):add(1,18)
        elif has('model'):add(1,20)
        elif not has('models'):add(1,16,17)
    if has('what is software|define software|what do we mean by software') and not has('design|specification|validation|evolution|requirements?|products?|development|testing'):add(1,10)
    if has('functional') and has('requirements?|nonfunctional'):add(2,8)
    if has('nonfunctional'):
        if has('classify|classification|categories|types|groups'):add(2,17,18,19)
        elif has('critical|important|why|problems?'):add(2,13,12)
        else:add(2,12)
    if has('user requirements?|user and system requirements?'):add(2,3)
    if has('system requirements?'):add(2,4)
    if has('requirements? engineering'):add(2,2)
    if has('requirements? (document|documentation)|srs'):add(2,27,28 if has('who|read|users') else 29)
    if has('requirements?|specification') and listing and not ids:add(3,6,7,8,9)
    if has('feasibility'):add(3,6)
    if has('elicitation'):add(3,7)
    if has('requirements? validation'):add(3,9)
    if has('software specification') and not ids:add(3,3,4)
    if has('software validation'):add(3,24)
    if has('software evolution|software validation and evolution'):add(3,26,27)
    if q=='implementation':add(3,19,20,21,22)
    if has('design activities|activities of (the )?(software )?design'):add(3,15,16,17)
    if has('agile manifesto|manifesto|agile values'):add(4,12)
    elif has('agile') and not has('scrum|xp|ai'):
        if has('principles?'):add(4,15,12)
        else:add(4,10,11)
    if has('pairprogramming') and not has('ai|agent|llm'):
        if pros or has('why'):add(4,35,36,37)
        else:add(4,34)
    if has('tdd|test first'):add(4,30,31,32)
    if has('user story|user stories'):
        if has('xp'):add(4,19,23)
        else:add(5,33)
    if has('xp') and not ids:add(4,18,19)
    if has('daily scrum|daily meeting|daily standup'):
        add(5,27 if has('questions?|yesterday|today|three') else 26)
    else:
        if has('productowner|who (?:is responsible for |manages |owns |orders ).*product backlog'):add(5,13,14)
        if has('scrummaster'):add(5,16,17,18)
        if has('sprint planning'):add(5,24)
        if has('sprint goal'):add(5,25)
        if has('sprint backlog|sprint and product backlog'):add(5,28)
        if has('sprint review|review and retrospective'):add(5,29)
        if has('retrospective|sprint retro'):add(5,30)
        if has('product backlog|product and sprint backlog') and not has('who'):add(5,32)
        if has('scrum team|scrum roles|roles in (a )?scrum|roles of (a )?scrum|members of.*scrum|people.*scrum') and not ids:
            add(5,11 if has('how many|large|big|size|ideal|number') else 9)
        if has('sprints?') and not ids:add(5,21,22,23)
        if has('scrum') and not ids:add(5,7,4)
    if has('prompt engineering'):add(6,10)
    elif has('llms?|ai|agent|agents'):
        if has('responsible|responsibility|accountable|accountability|pairprogramming'):add(6,16,14)
        elif has('risks?|limitations?|ethical|ethics'):add(6,24,25)
        elif has('agents?|autonomous'):add(6,17,18)
        elif has('testing|test generation'):add(6,20,21)
        elif has('llms?'):add(6,5,6)
        elif has('softwareengineering|software development|collaboration'):add(6,8,9,11)
    if has('aggregation'):add(7,57,58)
    if has('composition'):add(7,59)
    if has('actors?'):add(7,27,28)
    if has('include|includes') and has('extend|relationship|use case'):add(7,37)
    if has('extend|extends') and has('include|relationship|use case'):add(7,38)
    if has('use case diagram') and not ids:add(7,25,26)
    if has('class diagram') and not ids:add(7,43,44)
    if has('uml') and not ids:
        if has('views?'):add(7,10,11,12,13)
        elif has('diagrams?|types|groups'):add(7,15,16,17,18)
        else:add(7,7,8)
    return list(dict.fromkeys(ids))

class Course:
    def __init__(self,path=DATA):
        docs=json.loads(path.read_text(encoding='utf-8'))
        assert [len(doc['pages']) for doc in docs]==[51,32,28,38,38,57,69]
        self.pages={}
        self.index={}
        df=Counter()
        for c,doc in enumerate(docs,1):
            for i,text in enumerate(doc['pages'],1):
                key=c,i
                self.pages[key]=Page(c,i,text)
                if len(text.split())<6 or i==1 or (c==1 and i<=4):continue
                tokens=Counter(words(text))
                self.index[key]=(tokens,set(words(text.partition('\n')[0])),normal(text))
                df.update(tokens.keys())
        self.idf={w:math.log((1+len(self.index))/(0.5+freq)) for w,freq in df.items()}

    def search_terms(self,question,previous=''):
        q=normal(question)
        follow=previous and (not set(words(question)) or (len(q.split())<=14 and
             re.search(r'\b(it|its|they|them|their|that|this|those|these|which one|the other|what about|what else|how long|how many|and why)\b',q)))
        if follow and not anchors(q):
            q=normal(previous.splitlines()[0])+' '+q
        return q

    def has_topic(self,question,previous,pages):
        q=self.search_terms(question,previous)
        picks=set(anchors(q))
        terms=set(words(q))
        return any((p.chapter,p.number) in picks or
                   len(terms & self.index[(p.chapter,p.number)][1])>=2 for p in pages)

    def lookup(self,question,previous=''):
        q=self.search_terms(question,previous)
        picks=anchors(q)
        terms=set(words(q))
        # A match for one side of a comparison cannot establish the other side.
        if re.search(r'\b(compare|vs|versus|difference|differences|differ|contrast)\b',q):
            unknown=terms-set(self.idf)-{'contrast','distinguish','approach','thing','basic','differ','comparison','concept','explanation'}
            if unknown:return []
        weights={w:self.idf[w] for w in terms if w in self.idf}
        if not weights and not picks:return []
        scores={}
        for key,(tf,title,text) in self.index.items():
            score=sum(wt*((2.2*tf[w])/(tf[w]+1.2) + (1.35 if w in title else 0)) for w,wt in weights.items() if w in tf)
            if score:
                scores[key]=score
        rank=sorted(scores,key=scores.get,reverse=True)
        if not picks:
            if not rank:return []
            match=set(self.index[rank[0]][0]) & terms
            if len(match)<max(1,math.ceil(.55*len(terms))) or (len(match)==1 and
                (max(weights[w] for w in match)<1.9 or len(terms)>1)):return []
        chosen=picks[:5]
        covered=set().union(*(self.index[x][0] for x in picks if x in self.index))
        for k in rank:
            if len(chosen)>=max(3,len(picks)):break
            if k in chosen or scores[k]<.58*scores[rank[0]]:continue
            if picks and k[0] not in {c for c,_ in picks}:continue
            if picks and not (set(self.index[k][0]) & terms)-covered:continue
            chosen.append(k)
        return [self.pages[k] for k in chosen if k in self.index]

def evidence(pages):
    return '\n\n'.join(f'[Slide {i}] '+p.text[:1150] for i,p in enumerate(pages,1))[:4900]

def page_labels(pages):
    return '  ·  '.join(p.label for p in pages)

def quoted_page(raw,pages):
    """Semantic matches need a real excerpt before they can be labeled in-scope."""
    fields=raw.split('|')
    if len(fields)!=3:
        return None
    def literal(text):
        return ' '.join(re.findall(r'[a-z0-9]+',text.lower()))
    quote=literal(fields[-1])
    if len(quote.split())<5:
        return None
    return next((p for p in pages if ' '+quote+' ' in ' '+literal(p.text[:1150])+' '),None)

def supported_question(question,pages):
    """Block common unsupported requests even when their general topic is in the slides."""
    if not pages:
        return False
    src=' '.join(p.text.lower() for p in pages)
    q=question.lower()
    for query,required in (
        (r'\b(fast(er|est)?|slower|quick(er|est)?|speed|takes? less time)\b',r'\b(fast\w*|slow\w*|speed|quick\w*|less time|execution time)\b'),
        (r'\b(salar\w+|wage\w*|earn\w*|how much money)\b',r'\b(salar\w+|wage\w*|earn\w*|money)\b'),
        (r'\b(how long|duration|how many (minutes|days|weeks|months))\b',r'\b(minute\w*|hour\w*|day\w*|week\w*|month\w*|year\w*|duration|longest)\b'),
        (r'\b(what year|which year|in what year)\b',r'\b(19|20)\d\d\b'),
        (r'\b(who invented|who created|founder)\b',r'invent|creat|founder|developed by|introduced by')):
        if re.search(query,q) and not re.search(required,src):
            return False
    return True

def parse_answer(raw,pages):
    """Keep the original page objects as the exclusive source of reference labels."""
    raw=raw.strip()
    if not raw or re.match(r'^(NONE\b|N/A\b|NO_EVIDENCE\b)',raw,re.I):
        return None
    m=re.search(r'[\u4e00-\u9fff]',raw)
    if not m:
        return None
    before=raw[:m.start()]
    cut=before.rfind('|')
    if cut<0:cut=before.rfind('\n')
    if cut<0:cut=m.start()
    en=raw[:cut].strip(' \r\n|*')
    cn=raw[cut:].lstrip('| \r\n').split('|')[0].strip()
    cn=re.sub(r'\n[\s\d,\[\]]+$','',cn).strip()
    if not en or en.lower().startswith(('none','not found','not mentioned','no information')) or len(en.split())>85 or '|' in en:
        return None
    source=' '.join(p.text.lower() for p in pages)
    numbers=set(re.findall(r'\b\d+(?:\.\d+)?\b',source))
    for i,w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen'.split()):
        if re.search(r'\b'+w+r'\b',source):numbers.add(str(i))
    digits=set(re.findall(r'\b\d+(?:\.\d+)?\b',re.sub(r'(?m)^\s*\d+[.)] ','',en)))
    if digits-numbers:
        return None
    return en,cn
