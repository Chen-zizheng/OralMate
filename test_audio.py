"""Synthetic loopback regression checks. Never open a microphone or playback device."""
import numpy as np
import soxr
from listen import AudioBlocks, Phrases, Recognizer, sample


def run_test():
    model = Recognizer()
    speech = soxr.resample(sample(), 16000, 48000)
    speech = np.pad(speech / max(abs(speech)), (24000, 96000))
    noise = np.random.default_rng(42).standard_normal(len(speech)).astype('float32') * .001
    for name, gain, sign, hiss in [
        ('normal', .3, 1, 0), ('quiet', .001, 1, 0),
        ('inverted', .3, -1, 0), ('hiss', .3, 1, 1),
        ('silence', 0, 1, 0), ('noise only', 0, 1, 1), ('long wait', .3, 1, 1),
    ]:
        left = gain * speech + hiss * noise
        pcm = np.rint(np.column_stack([left, sign*left]) * 32768).astype('<i2')
        if name == 'long wait':
            pcm = np.concatenate([np.tile(pcm[:24000],(40,1)),pcm])
        result = []
        stream = AudioBlocks(48000, 2)
        p = Phrases(lambda i, a, final: result.append((i,a,final)))
        count = 0
        for offset in range(0,len(pcm),4800):
            for block in stream.push(pcm[offset:offset+4800].tobytes()):
                count += 1
                p.feed(block)
        for block in stream.push(last=True):
            count += 1
            p.feed(block)
        assert count == (len(pcm)+4799)//4800
        finals = [a for i,a,final in result if final]
        if gain:
            assert len(finals) == 1, (name,len(finals))
            assert len(finals[0]) < 11*16000
            assert any(not final for _,_,final in result)
            q = model.decode(finals[0]).lower()
            assert all(word in q for word in ('unit testing','integration testing','simple example')),q
            print('PASS',name,q,flush=True)
        else:
            assert not result
            p.finish()
            assert not any(model.decode(a,final=f) for _,a,f in result)
            print('PASS',name,flush=True)
    for rate in (16000,44100,48000):
        stream = AudioBlocks(rate,1)
        data = np.ones(rate,dtype='<i2')*1000
        blocks = [b for i in range(0,rate,733) for b in stream.push(data[i:i+733].tobytes())]
        blocks.extend(stream.push(last=True))
        assert len(blocks) == 10 and all(b.shape==(1600,) for b in blocks)
        np.testing.assert_allclose(np.concatenate(blocks)[300:-300],1000/32768,atol=1e-5)
    print('PASS streaming and stop flush')


if __name__ == '__main__':
    run_test()
