"""WASAPI output only. No microphone, disk recording, or network audio."""
from pathlib import Path
from collections import deque
import queue
import wave
import numpy as np
import pyaudiowpatch as pa
import soxr
from faster_whisper import WhisperModel
from faster_whisper.vad import get_speech_timestamps, get_vad_model

BASE = Path(__file__).resolve().parent
MIN_RMS = .00008

def mono_pcm(data, channels):
    samples = np.frombuffer(data, dtype='<i2').reshape(-1, channels).astype('float32') / 32768
    if channels == 1:
        return samples[:, 0]
    mix = samples.mean(axis=1)
    if channels == 2:
        # If combining the channels nearly cancels the signal, keep one side.
        power = np.mean(samples*samples, axis=0)
        if np.mean(mix*mix) < .1 * max(power):
            return samples[:, 0].copy()
    return mix

def normalize(audio):
    peak = float(np.max(np.abs(audio)))
    return audio * min(500, .85 / max(peak, 1e-6))

class AudioBlocks:
    """Keep the resampling filter continuous across WASAPI callbacks."""
    def __init__(self, rate, channels):
        self.rate = rate
        self.channels = channels
        self.converter = soxr.ResampleStream(rate,16000,1,quality='HQ')
        self.tail = np.empty(0,dtype='float32')

    def push(self, data=None, *, last=False):
        if last:
            pcm = np.empty(0,dtype='float32')
        elif data is None:
            pcm = np.zeros(self.rate//10,dtype='float32')
        else:
            pcm = mono_pcm(data, self.channels)
        audio = np.concatenate((self.tail, self.converter.resample_chunk(pcm, last=last)))
        n = len(audio)//1600*1600
        self.tail = audio[n:].copy()
        yield from audio[:n].reshape(-1,1600)
        if last and len(self.tail):
            yield np.pad(self.tail, (0,1600-len(self.tail)))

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

    def decode(self, audio, final=True):
        if not len(audio) or np.max(np.abs(audio)) < MIN_RMS:
            return ''
        audio = normalize(audio)
        spans = get_speech_timestamps(audio, threshold=.32, min_speech_duration_ms=120, speech_pad_ms=250)
        if not spans:
            return ''
        segments,_ = self.model.transcribe(audio[spans[0]['start']:spans[-1]['end']],
                language='en', beam_size=3 if final else 1, temperature=0, without_timestamps=True,
                condition_on_previous_text=False, max_new_tokens=200)
        return ' '.join(s.text.strip() for s in segments if s.avg_logprob > -1.15).strip()

class Phrases:
    """Input is 100 ms of mono PCM per step. Send provisional text before the pause."""
    def __init__(self, submit):
        self.lead = deque(maxlen=4)
        self.frames = []
        self.silent = self.voiced = 0
        self.heard_voice = False
        self.submit = submit
        self.uid = 0

    def feed(self, frame):
        level = float(np.sqrt(np.mean(frame*frame)))
        sound = level > MIN_RMS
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
        if not final and sound and length >= 15 and length % 3 == 0:
            # A fan or a low background hiss can keep the level above MIN_RMS
            # after speech ends. Look for an actual voice followed by a pause.
            recent = normalize(np.concatenate(self.frames[-30:]))
            spans = get_speech_timestamps(recent, threshold=.32, min_speech_duration_ms=64,
                                          min_silence_duration_ms=150, speech_pad_ms=0)
            self.heard_voice |= bool(spans)
            if length == 30 and not self.heard_voice:
                # Do not let steady noise use up a question's 23-second budget.
                self.frames = self.frames[-6:]
                self.voiced = sum(float(np.mean(f*f)) > MIN_RMS**2 for f in self.frames)
                return level
            final = bool(spans and len(recent) - spans[-1]['end'] >= 17600)
        if final:
            self.finish()
        elif self.voiced >= 3 and length >= 30 and (length-30)%34 == 0 and self.silent<4:
            self.submit(self.uid, np.concatenate(self.frames), False)
        return level

    def finish(self):
        frames,self.frames = self.frames,[]
        voiced,self.voiced = self.voiced,0
        self.silent = 0
        self.heard_voice = False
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
        blocks = AudioBlocks(rate, channels)
        try:
            opened()
            while not stop.is_set():
                try:
                    data = fifo.get(timeout=.14)
                except queue.Empty:
                    if not stream.is_active() and not stop.is_set():
                        raise RuntimeError("播放设备已断开，请刷新后重试")
                    data = None
                for block in blocks.push(data):
                    meter(phrases.feed(block))
        finally:
            try:
                stream.close()
                # Only consume blocks already captured before the stop request.
                while not fifo.empty():
                    for block in blocks.push(fifo.get_nowait()):
                        phrases.feed(block)
                for block in blocks.push(last=True):
                    phrases.feed(block)
            finally:
                phrases.finish()
