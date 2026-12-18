"""Install a private Windows runtime. All remote assets are pinned by SHA-256."""
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import zipfile

def fetch(command, path, size):
    with subprocess.Popen(command) as job:
        while job.poll() is None:
            if path.exists() and size > 1_000_000:
                print('PROGRESS', min(100, 100*path.stat().st_size//size), flush=True)
            try:
                job.wait(timeout=0.6)
            except subprocess.TimeoutExpired:
                continue
        if job.returncode:
            raise subprocess.CalledProcessError(job.returncode,command)

BASE = Path(__file__).resolve().parent
RUNTIME = BASE / '.runtime'
W = 'https://huggingface.co/Systran/faster-whisper-small.en/resolve/d1d751a5f8271d482d14ca55d9e2deeebbae577f/'
Q = 'https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/'
ENGINE = 'https://github.com/ggml-org/llama.cpp/releases/download/b13418/llama-b13418-bin-win-vulkan-x64.zip'
ENGINE_HASH = 'a11727d76da7202156f9f06b46a06b043d09c6071465c590301c45f25cb8ea0a'
MODELS = [
    ('english/config.json', W+'config.json', 2657, '666a9605530ac1f61fa8177f3702b4dacec9966749e42610839fcc32661d5fae'),
    ('english/tokenizer.json', W+'tokenizer.json', 2128466, '929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df'),
    ('english/vocabulary.txt', W+'vocabulary.txt', 422309, 'ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf'),
    ('english/model.bin', W+'model.bin', 483545366, '62b2a45b05ee59acb4a5341b33ee35e041395d378d418a18acfe4c9e768ee37a'),
    ('qwen.gguf', Q+'Qwen3-4B-Instruct-2507-Q4_K_M.gguf', 2497281120, '3605803b982cb64aeAD44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597'.lower()),
]

def sha(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()

def download(path,url,size,digest):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if path.stat().st_size==size and sha(path)==digest:
            return
        raise ValueError(f'Unexpected file {path.name}. Move it out of the folder and retry.')
    print('Downloading',path.name,flush=True)
    tmp=path.with_name(path.name+'.part')
    curl=['curl.exe','-q','--proto','=https','--proto-redir','=https','-fsSL','--retry','3',
          '--connect-timeout','30','--speed-time','90','--speed-limit','100','-o',str(tmp)]
    if not tmp.exists() or tmp.stat().st_size!=size:
        resume=tmp.exists() and 0<tmp.stat().st_size<size
        try:
            fetch(curl+(['-C','-'] if resume else [])+[url],tmp,size)
        except subprocess.CalledProcessError as exc:
            if not resume or exc.returncode not in (33,36):
                raise
            fetch(curl+[url],tmp,size)
    if tmp.stat().st_size!=size or sha(tmp)!=digest:
        tmp.unlink(missing_ok=True)
        raise ValueError(f'{path.name} checksum failed. Please retry.')
    tmp.replace(path)

def ready(path,expected):
    return path.exists() and path.read_text().strip()==expected

def install():
    os.chdir(BASE)
    if Path(sys.prefix).resolve()!= (RUNTIME/'python').resolve():
        raise ValueError('Please use Start.cmd for the private Python runtime.')
    deps=BASE/'requirements.txt'
    marker=RUNTIME/'deps.ready'
    version=sha(deps)
    if not ready(marker,version):
        print('[2/4] Installing Python packages...',flush=True)
        wheels=RUNTIME/'wheels'
        source=['--no-index','--find-links',str(wheels)] if wheels.exists() else ['--index-url','https://pypi.org/simple']
        subprocess.run([sys.executable,'-I','-m','pip','--isolated','--disable-pip-version-check',
            'install','--only-binary=:all:','--no-cache-dir','--require-hashes','--no-compile',
            '--no-warn-script-location',*source,'-r',str(deps)],check=True)
        subprocess.run([sys.executable,'-I','-B','-c',
            'import tkinter, numpy, soxr, faster_whisper, onnxruntime, pyaudiowpatch'],check=True)
        marker.write_text(version)
    engine=BASE/'engine'
    marker=RUNTIME/'engine.ready'
    if not ready(marker,ENGINE_HASH) or not all((engine/name).exists() for name in
            ('llama-server.exe','llama-server-impl.dll','ggml.dll','llama.dll','ggml-base.dll')):
        print('[3/4] Preparing llama.cpp...',flush=True)
        archive=RUNTIME/'llama.zip'
        download(archive,ENGINE,30913214,ENGINE_HASH)
        with zipfile.ZipFile(archive) as bundle:
            for name in bundle.namelist():
                if Path(name).name==name and (name.endswith('.dll') or name=='llama-server.exe' or name.startswith('LICENSE')):
                    bundle.extract(name,engine)
        marker.write_text(ENGINE_HASH)
    for name,url,size,digest in MODELS:
        path=BASE/'models'/name
        marker=RUNTIME/(path.name+'.verified')
        if path.exists() and ready(marker,f'{digest}:{size}:{path.stat().st_mtime_ns}') and path.stat().st_size==size:
            continue
        print('[4/4] Preparing',name,flush=True)
        download(path,url+'?download=true',size,digest)
        marker.write_text(f'{digest}:{size}:{path.stat().st_mtime_ns}')
    print('[Course] Preparing local lecture index...',flush=True)
    try:
        subprocess.run([sys.executable,'-I','-B','-X','utf8',str(BASE/'course_setup.py')],
                       check=True,timeout=140)
    except (OSError,subprocess.SubprocessError) as exc:
        print('Course unavailable. Run Start.cmd again to retry.',exc,flush=True)
    print('Ready.',flush=True)

if __name__=='__main__':
    try:
        install()
    except Exception as exc:
        print('Setup error:',exc,file=sys.stderr)
        sys.exit(1)
