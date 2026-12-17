"""Approximate Mandarin reading aids. No model calls and no changes to the answer.
cmu-en.tsv.gz is the first pronunciation of 124911 English entries from
https://github.com/cmusphinx/cmudict/tree/74790861f652b15e4ac49015a90074ad62a27690
with stress marks removed. See CMUdict-LICENSE.txt.
"""
from functools import lru_cache
import gzip
from pathlib import Path
import re

# Common weak forms and terms students see often.
WORDS=dict(pair.split('=',1) for pair in """
i=爱 you=优 he=希 she=希 it=伊特 its=伊茨 we=威 they=贼 me=米 us=阿斯 them=泽姆
my=麦 our=奥尔 your=尤尔 their=泽尔 his=希兹 her=赫尔 these=迪兹 those=奏兹
this=迪斯 that=戴特 here=希尔 there=泽尔 who=胡 what=沃特 how=豪 where=威尔
when=温 why=歪 which=维奇 if=伊夫 then=怎 so=搜 because=比考兹 also=奥尔搜
and=安德 or=奥尔 but=巴特 as=艾兹 for=佛尔 from=弗拉姆 by=拜 to=图 at=艾特
in=因 on=昂 out=奥特 up=阿普 off=奥夫 of=厄夫 with=威兹 without=威道特
the=泽 a=呃 an=安 is=伊兹 are=阿尔 am=艾姆 was=沃兹 were=沃尔 be=比 been=宾
can=肯 can't=坎特 cannot=坎诺特 could=库德 would=伍德 should=舒德 will=威尔
don't=东特 doesn't=达怎特 didn't=迪登特 it's=伊茨 i'm=爱姆 that's=戴茨
do=杜 does=达兹 did=迪德 not=诺特 no=诺 yes=耶斯 have=哈夫 has=哈兹 had=哈德
one=万 two=图 three=斯瑞 four=佛尔 five=法伊夫 six=西克斯 seven=塞文 eight=诶特 nine=奈恩 zero=齐柔
first=佛斯特 last=拉斯特 only=欧恩利 each=伊奇 both=波思 all=奥尔 another=厄纳泽
some=萨姆 other=阿泽 many=梅尼 more=莫尔 less=莱斯 same=塞姆 different=迪弗伦特
like=莱克 such=萨奇 good=古德 bad=拜德 easy=伊兹易 easier=伊兹耶尔 simple=辛普尔
small=斯莫尔 big=比格 new=纽 old=欧德 main=梅因 important=因波滕特 useful=优斯福
part=帕特 parts=帕茨 piece=皮斯 pieces=皮西兹 single=辛格尔 alone=厄隆 together=特盖泽
early=厄利 fast=法斯特 faster=法斯特儿 quickly=奎克利 usually=优如厄利 always=奥尔威兹
before=比佛尔 after=阿夫特儿 instead=因斯泰德 between=比推恩 just=贾斯特
use=优兹 uses=优兹伊兹 using=优津 used=优兹德 help=海尔普 helps=海尔普斯
let=莱特 lets=莱茨 find=发因德 finds=发因兹 fix=菲克斯 catch=凯奇 catches=凯奇兹
see=西 say=塞 get=盖特 give=吉夫 make=梅克 makes=梅克斯 keep=基普 take=忒克
put=普特 go=勾 back=拜克 add=艾德 call=考尔 called=考尔德 tell=泰尔
need=尼德 want=旺特 think=辛克 know=诺 write=赖特 read=瑞德 change=切因吉 changes=切因吉兹
check=切克 checks=切克斯 checking=切金 work=沃克 works=沃克斯 working=沃金
run=兰 runs=兰兹 running=拉宁 save=塞夫 store=斯托尔 show=秀 means=米恩兹
create=克里诶特 build=比尔德 send=森德 start=斯塔特 stop=斯托普 fail=菲尔 fails=菲尔兹
correctly=克瑞克特利 well=威尔 way=威 example=伊格赞普尔 difference=迪弗伦斯
unit=尤尼特 units=尤尼茨 test=泰斯特 tests=泰斯茨 testing=泰斯廷 integration=因特格瑞申
software=索夫特韦尔 development=迪韦勒普门特 developer=迪韦勒珀 developers=迪韦勒珀兹
code=寇德 coding=寇丁 bug=巴格 bugs=巴格兹 error=艾若尔 errors=艾若兹 problem=普罗布勒姆
problems=普罗布勒姆兹 function=芬克申 functions=芬克申兹 system=西斯特姆 systems=西斯特姆兹
data=得塔 database=得塔贝斯 login=洛格因 form=佛姆 user=优泽 username=优泽内姆 password=帕斯沃德
program=普柔格兰姆 programming=普柔格兰明 computer=肯皮尤特 language=兰圭吉
object=奥布杰克特 objects=奥布杰克茨 oriented=奥瑞恩提德 class=克拉斯 classes=克拉西兹
method=梅瑟德 methods=梅瑟兹 name=内姆 value=瓦留 values=瓦留兹 variable=韦瑞厄博
interface=因特费斯 abstract=艾布斯特拉克特 implementation=因普勒门忒申
polymorphism=波利莫菲泽姆 encapsulation=因凯普苏莱申 inheritance=因海瑞滕斯 abstraction=艾布斯特拉克申
module=莫久尔 modules=莫久尔兹 component=肯坡嫩特 components=肯坡嫩茨
design=迪宰恩 pattern=帕滕 project=普罗杰克特 version=佛珍 control=肯绰尔
file=法伊尔 files=法伊尔兹 memory=梅默瑞 time=泰姆 type=泰普 types=泰普斯
server=瑟弗 client=克莱恩特 request=瑞奎斯特 response=瑞斯庞斯 network=奈特沃克
stack=斯泰克 queue=丘 array=厄瑞 loop=路普 list=利斯特 string=斯特林
java=加瓦 python=派森 git=吉特 github=吉特哈布 scrum=斯克拉姆 agile=艾捷尔
debug=迪巴格 debugging=迪巴金 refactoring=瑞法克特林 algorithm=艾尔格瑞泽姆
connect=克内克特 draw=卓 circle=瑟克尔 square=斯奎尔 shape=谢普
multiple=马尔提普尔 maintainable=门忒讷博 maintain=门忒恩 javascript=加瓦斯克里普特
docker=多克尔 isolated=艾瑟雷提德 deployment=迪普洛伊门特 continuous=肯提纽厄斯
feature=菲彻 features=菲彻兹 specific=斯佩西菲克 clear=克利尔 correctly=克瑞克特利
quick=奎克 safe=塞夫 safer=塞弗尔 issue=伊休 issues=伊休兹 break=布雷克
breaking=布雷金 bigger=比格尔 cause=考兹 causes=考兹伊兹 hard=哈德 learn=勒恩
wrong=容 right=赖特 sure=舒尔 return=瑞特恩 returns=瑞特恩兹 result=瑞扎尔特
allows=厄劳兹 allow=厄劳 input=因普特 output=奥特普特 error=艾若尔 process=普若塞斯
operation=奥珀瑞申 operations=奥珀瑞申兹 access=艾克塞斯 information=因佛梅申
manage=麦尼吉 protect=普若泰克特 remove=瑞穆夫 insert=因瑟特 delete=迪利特
separate=塞珀瑞特 write=赖特 order=奥德尔 online=昂莱恩 web=韦布 app=艾普
internal=因特纳尔 details=迪忒尔兹 methods=梅瑟兹 tools=图尔兹 team=提姆
clients=克莱恩茨 classmate=克拉斯梅特 server=瑟弗 query=奎瑞 button=巴滕
""".split())
LETTERS=dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ','诶 比 西 迪 伊 艾夫 吉 艾奇 爱 杰 开 艾尔 艾姆 恩 欧 皮 丘 阿尔 艾斯 提 优 维 达不留 艾克斯 歪 贼德'.split()))
DIGITS=[WORDS[x] for x in 'zero one two three four five six seven eight nine'.split()]
SPECIAL={'c++':'西·普拉斯·普拉斯','c#':'西·夏普','.net':'多特奈特','o(n)':'欧·恩','http':'艾奇·提·提·皮',
         'api':'诶·皮·爱','sql':'艾斯·丘·艾尔','ui':'优·爱','html':'艾奇·提·艾姆·艾尔'}
# ARPAbet onset + vowel combinations. Approximate, not phonetic transcription.
VOWELS='AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW'.split()
TABLE="""_ 阿 艾 呃 奥 奥 爱 埃 厄 诶 伊 伊 欧 欧伊 乌 乌
B 巴 拜 伯 博 鲍 拜 贝 波 贝 比 比 波 博伊 布 布
P 帕 派 珀 泼 跑 派 佩 珀 佩 皮 皮 坡 坡伊 普 普
D 达 戴 德 多 道 代 戴 德 得 迪 迪 豆 多伊 杜 杜
T 塔 泰 特 托 淘 泰 泰 特 忒 提 提 托 托伊 图 图
G 嘎 盖 格 果 高 盖 盖 格 给 吉 吉 勾 果伊 古 古
K 卡 凯 克 考 考 凯 凯 克 克诶 基 基 寇 阔伊 库 库
F 法 发 弗 佛 法奥 法伊 费 佛 费 菲 菲 佛 佛伊 夫 夫
V 瓦 瓦 沃 沃 沃奥 外 韦 沃 韦 维 维 沃 沃伊 伍 乌
M 马 麦 默 莫 毛 麦 梅 默 梅 米 米 莫 莫伊 穆 穆
N 纳 奈 呢 诺 闹 奈 内 呢 内 尼 尼 诺 诺伊 努 努
L 拉 莱 勒 洛 劳 莱 雷 勒 雷 利 利 楼 洛伊 鲁 路
R 拉 瑞 若 若 饶 赖 瑞 若 瑞 瑞 瑞 柔 若伊 鲁 如
S 萨 赛 瑟 索 萨奥 塞 塞 瑟 塞 西 西 搜 索伊 苏 苏
Z 扎 宰 泽 佐 早 宰 泽 泽 贼 兹 兹 奏 佐伊 祖 祖
SH 沙 夏 舍 绍 绍 晒 谢 舍 谢 希 希 秀 秀伊 舒 舒
CH 查 柴 彻 绰 超 柴 切 彻 切 奇 奇 抽 绰伊 楚 楚
JH 扎 宅 杰 乔 焦 宅 杰 杰 杰 吉 吉 乔 乔伊 朱 朱
HH 哈 海 赫 霍 豪 海 嘿 赫 黑 希 希 厚 霍伊 胡 胡
W 瓦 外 沃 沃 哇 歪 威 沃 威 威 威 沃 沃伊 伍 乌
Y 亚 耶 耶 哟 要 亚伊 耶 耶 耶 伊 伊 哟 哟伊 优 优"""
CV={}
for row in TABLE.splitlines():
    key,*chars=row.split()
    assert len(chars)==len(VOWELS)
    CV[key]=dict(zip(VOWELS,chars))
CV.update(TH=CV['S'],DH=CV['Z'],ZH=CV['JH'])
C=dict(zip('B P D T G K F V M N L R S Z SH CH JH HH W Y TH DH ZH NG'.split(),
           '布 普 德 特 格 克 夫 夫 姆 恩 尔 尔 斯 兹 什 奇 吉 赫 乌 伊 思 泽 日 恩'.split()))
PAIR={'AH N':'恩','AE N':'安','IH N':'因','IY N':'音','EH N':'恩','UW N':'温',
      'AA N':'昂','AO N':'昂','IH NG':'英','AE NG':'昂','AH NG':'昂','AO NG':'昂',
      'AH L':'尔','AH M':'姆','SH AH N':'申','ZH AH N':'珍','T IH NG':'廷',
      'D IH NG':'丁','N IH NG':'宁','K IH NG':'金','B IH NG':'宾','L IH NG':'林',
      'S IH NG':'辛','S AH N':'森','T AH N':'滕','D AH N':'登','M AH N':'门',
      'K AH N':'肯','K AE N':'坎','T EH N':'滕','M EH N':'门','S EH N':'森',
      'P AH L':'普尔','B AH L':'博','K AH L':'克尔','T AH L':'特尔'}

@lru_cache(maxsize=1)
def lexicon():
    with gzip.open(Path(__file__).with_name('cmu-en.tsv.gz'),'rt',encoding='ascii') as f:
        return dict(line.rstrip().split('\t',1) for line in f)

def convert(phones):
    p=phones.split()
    result=[]
    i=0
    while i<len(p):
        a,b,c=(p[i:i+3]+['',''])[:3]
        triple=' '.join((a,b,c))
        pair=' '.join((a,b))
        if triple in PAIR and (i+3==len(p) or p[i+3] not in VOWELS):
            result.append(PAIR[triple])
            i+=3
        elif pair in PAIR and c not in VOWELS:
            result.append(PAIR[pair])
            i+=2
        elif a in CV and b in VOWELS:
            result.append(CV[a][b])
            i+=2
        else:
            result.append(CV['_'].get(a,C.get(a,'')))
            i+=1
    return ''.join(result)

@lru_cache(maxsize=4096)
def word_hint(word):
    key=word.lower()
    if key in SPECIAL:
        return SPECIAL[key]
    if word.isdigit():
        return '·'.join(DIGITS[int(x)] for x in word)
    if word.isupper() and len(word)<=5 and key not in WORDS:
        return '·'.join(LETTERS[x] for x in word)
    if key in WORDS:
        return WORDS[key]
    if key.endswith("'s"):
        return word_hint(word[:-2])+'兹'
    if word.endswith('s') and word[:-1].isupper():
        return word_hint(word[:-1])+'兹'
    if key in lexicon():
        return convert(lexicon()[key])
    chunks=re.findall(r'[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+',word)
    if len(chunks)>1:
        return '·'.join(word_hint(x) for x in chunks)
    return '—'

@lru_cache(maxsize=4096)
def hint(token):
    token=token.replace('’',"'")
    pieces=re.findall(r"(?i)\.net|c\+\+|c#|o\(n\)|[a-z]+(?:'[a-z]+)*|[0-9]+",token)
    return '·'.join(word_hint(x) for x in pieces)
