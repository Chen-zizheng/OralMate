"""Download verified public lectures at install time. Do not redistribute slide text."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import unicodedata

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'course-data'
BASE = 'https://users.iit.uni-miskolc.hu/~mileff/sweng/'
PDFS = [
    ('Chapter1.pdf', 51, '4ae47514f5269ac2d682aa394019b40d7c0bfbd5c2024138126a456548e7a612'),
    ('Chapter2.pdf', 32, '6ffaf692a552276836e5c5af784f8a839d849979f84b8d6811a0246826b7847e'),
    ('Chapter3.pdf', 28, 'c29dd87718ca167b11e3cd7dbc103c0f389c26321121be16c5daa6f777e60fe4'),
    ('Chapter4.pdf', 38, 'ade6cb78561a04a80a32ec69bf63b1c12345d33df96c4662825f5baac9acca40'),
    ('Chapter5.pdf', 38, '5556e0712443604eec37cdb3897db04d254d7f2141e8b0665dd4fd57e39f19dd'),
    ('Chapter%206%20-%20AI%20based%20SW%20development.pdf', 57, '341e3fb7ae1c5bb6f4198fb8791dedced9aee4869d82f876b1d4b96596273e58'),
    ('UML_1.pdf', 69, 'b294d5687b46b898d1d79e1f88f3baf5673322c3c70b82df7a183dbd387fd95e'),
]
WHEEL = 'https://files.pythonhosted.org/packages/98/7f/2652eb83be862f3486bbebd884f1a5418ee3cc8f771247348b3874548811/pypdf-7.4.1-py3-none-any.whl'
WHEEL_HASH = '0704ea479dc0c794e559dfc90fa0855abf13b92dc3a8c67ceef09b77b822391a'


def obtain(url, target, digest):
    def valid(path):
        return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest
    if valid(target):
        return
    temp = target.with_suffix(target.suffix + '.part')
    subprocess.run(['curl.exe', '-q', '--proto', '=https', '--proto-redir', '=https',
                    '-fsSL', '--retry', '1', '--connect-timeout', '8', '--max-time', '25',
                    '--max-filesize', '6000000', '-o', str(temp), url], check=True)
    if not valid(temp):
        raise ValueError(f'Unexpected checksum for {target.name}')
    temp.replace(target)


def extract(page, number):
    text = unicodedata.normalize('NFKC', page.extract_text()).replace('\u00ad', '')
    lines = [s.strip() for s in text.splitlines() if s.strip() and s.strip() != str(number)]
    bullets = re.split('[⦿●○⚫•▪◦]', ' '.join(lines))
    return '\n'.join(re.sub(r'\s+', ' ', b.strip()) for b in bullets if b.strip())


def main():
    DATA.mkdir(exist_ok=True)
    index = DATA / 'slides.json'
    if index.exists():
        try:
            rows = json.loads(index.read_text(encoding='utf-8'))
            if [(r['sha256'],len(r['pages'])) for r in rows] == [(h,n) for _,n,h in PDFS]:
                return
        except (ValueError, KeyError, TypeError):
            pass
    wheel = DATA / WHEEL.rsplit('/',1)[1]
    obtain(WHEEL, wheel, WHEEL_HASH)
    sys.path.insert(0, str(wheel))
    from pypdf import PdfReader
    docs = []
    for i, (name, count, digest) in enumerate(PDFS, 1):
        pdf = DATA / f'{i}.pdf'
        obtain(BASE + name, pdf, digest)
        reader = PdfReader(pdf)
        if len(reader.pages) != count:
            raise ValueError(f'Unexpected page count in lecture {i}')
        rows = [extract(page,n) for n,page in enumerate(reader.pages,1)]
        docs.append(dict(url=BASE+name,sha256=digest,pages=rows))
        print(f'Lecture {i} of 7 verified.',flush=True)
    tmp = index.with_suffix('.tmp')
    tmp.write_text(json.dumps(docs,ensure_ascii=False),encoding='utf-8')
    tmp.replace(index)


if __name__ == '__main__':
    main()
