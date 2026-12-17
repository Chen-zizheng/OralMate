"""WASAPI output only. No microphone, disk recording, or network audio."""
from pathlib import Path
from collections import deque
import queue
import time
import wave
import numpy as np
import pyaudiowpatch as pa
import soxr
from faster_whisper import WhisperModel
from faster_whisper.vad import get_speech_timestamps, get_vad_model

BASE = Path(__file__).resolve().parent

def devices():
    with pa.PyAudio() as api:
        rows = list(api.get_loopback_device_info_generator())
        try:
            default = api.get_default_wasapi_loopback()['index']
            rows.sort(key=lambda d: d['index'] != default)
        except Exception:
            pass
        return [r['name'] for r in rows]

def sample():
    with wave.open(str(BASE/'example.wav')) as w:
        raw = np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype('float32') / 32768
        return soxr.resample(raw,w.getframerate(),16000)

class Recognizer:
    def __init__(self):
        self.model = WhisperModel(str(BASE/'models/english'),device='cpu',compute_type='int8',
                                  cpu_threads=8,local_files_only=True)
        get_vad_model()

    def decode(self, audio):
        peak = np.max(np.abs(audio))
        if peak < .0002:
            return ''
        audio = audio * min(30, .85 / peak)
        spans = get_speech_timestamps(audio, threshold=.32, min_speech_duration_ms=120, speech_pad_ms=250)
        if not spans:
            return ''
        segments,_ = self.model.transcribe(audio[spans[0]['start']:spans[-1]['end']],
                language='en', beam_size=1, temperature=0, without_timestamps=True,
                condition_on_previous_text=False, max_new_tokens=200)
        return ' '.join(s.text.strip() for s in segments if s.avg_logprob > -1.15).strip()

class Phrases:
    """Input is 100 ms of mono PCM per step. Send provisional text before the pause."""
    def __init__(self, submit):
        self.lead = deque(maxlen=4)
        self.frames = []
        self.silent = self.voiced = 0
        self.submit = submit
        self.uid = 0

    def feed(self, frame):
        level = float(np.sqrt(np.mean(frame*frame)))
        sound = level > .00045
        if not self.frames:
            if not sound:
                self.lead.append(frame)
                return level
            self.uid += 1
            self.frames = list(self.lead)
            self.lead.clear()
        self.frames.append(frame)
        self.voiced += int(sound)
        self.silent = 0 if sound else self.silent + 1
        length = len(self.frames)
        final = self.silent >= 11 or length >= 230
        if final:
            self.finish()
        elif self.voiced >= 3 and length >= 30 and (length-30)%34 == 0 and self.silent<4:
            self.submit(self.uid, np.concatenate(self.frames), False)
        return level

    def finish(self):
        frames,self.frames = self.frames,[]
        voiced,self.voiced = self.voiced,0
        self.silent = 0
        self.lead.extend(frames[-3:])
        if voiced >= 3:
            self.submit(self.uid, np.concatenate(frames), True)

def capture(device, stop, submit, meter, opened):
    with pa.PyAudio() as api:
        d=next((x for x in api.get_loopback_device_info_generator() if x['name']==device),None)
        if not d:
            raise RuntimeError('设备已变化，请刷新设备后重新选择')
        rate, channels = int(d['defaultSampleRate']), d['maxInputChannels']
        fifo = queue.Queue(maxsize=60)
        def callback(data, n, info, flags):
            if stop.is_set():
                return (None,pa.paComplete)
            try:
                fifo.put_nowait(data)
            except queue.Full:
                pass
            return (None,pa.paContinue)
        stream=api.open(format=pa.paInt16, channels=channels, rate=rate, input=True,
                        input_device_index=d['index'],frames_per_buffer=rate//10,
                        stream_callback=callback)
        phrases = Phrases(submit)
        try:
            opened()
            while not stop.is_set():
                try:
                    data = fifo.get(timeout=.14)
                    pcm = np.frombuffer(data,dtype='<i2').reshape(-1,channels).mean(axis=1,dtype=np.float32)/32768
                    block = soxr.resample(pcm,rate,16000,quality='LQ')
                except queue.Empty:
                    if not stream.is_active() and not stop.is_set():
                        raise RuntimeError("播放设备已断开，请刷新后重试")
                    block = np.zeros(1600, dtype=np.float32)
                meter(phrases.feed(block))
        finally:
            try:
                stream.close()
                # Only consume blocks already captured before the stop request.
                while not fifo.empty():
                    pcm = np.frombuffer(fifo.get_nowait(),dtype='<i2').reshape(-1,channels).mean(axis=1,dtype=np.float32)/32768
                    phrases.feed(soxr.resample(pcm,rate,16000,quality='LQ'))
            finally:
                phrases.finish()
