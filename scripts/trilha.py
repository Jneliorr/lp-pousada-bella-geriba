"""Pequena composição instrumental original para o passeio. 4/4, 96 bpm."""
import numpy as np
import wave
from scipy.signal import butter, sosfilt

def compose(file):
    rate=44100
    rng=np.random.default_rng(123)
    master=np.zeros((rate*46,2))
    def voice(at, length, key, amp, pan=.5, lead=False, bass=False):
        start=int(at*rate)
        t=np.arange(int(length*rate))/rate
        hz=440*2**((key-69)/12)
        ph=2*np.pi*hz*t
        # Cordas de nylon e melodia com timbre de piano elétrico
        note=np.sin(ph+.36*np.exp(-5*t)*np.sin(2*ph))
        if not bass:
            note+=np.sin(ph*2.001)*.32*np.exp(-2*t)+np.sin(ph*3.005)*.14*np.exp(-3*t)
            note+=np.sin(ph*4.01)*.06*np.exp(-8*t)
        if lead:
            note+=.46*np.sin(ph*.997)
        env=(1-np.exp(-t*(65 if lead else 240)))*np.exp(-t*(1.7 if lead else 2.65))
        env*=np.clip((length-t)/.14,0,1)
        master[start:start+len(t)]+=((amp*env*note)[:,None]*[1-pan,pan])
    chords=[
        (38,[53,57,60,64]),(36,[52,55,59,62]),(34,[50,53,57,60]),(33,[48,52,55,59]),
        (31,[50,53,57,58]),(36,[52,55,58,62]),(29,[48,52,57,60]),(33,[49,55,58,64])]
    melody=[[69,72,76,74],[72,67],[65,69,72,69],[67,64],
            [65,70,74],[76,74,72,70],[69,67,65],[64,67,69,73],
            [76,77,76,72],[74,72,67],[69,72,74],[72,67,64],
            [65,69,70,74],[76,74,72,67],[69,72,67],[65]]
    for bar in range(17):
        at=bar*2.5+.04
        root,ch=chords[bar%8 if bar<15 else 6]
        voice(at,1.9,root,.21,bass=True)
        if bar<16:voice(at+1.25,1.15,root+7,.16,bass=True)
        for off,vol in [(0,1),(.9375,.65),(1.56,.91),(2.18,.6)]:
            if bar>=15 and off>0:continue
            for j,k in enumerate(ch):
                voice(at+off+j*.018,1.3,k,.072*vol,.32+j*.12)
        if bar<16:
            for j,k in enumerate(melody[bar]):
                voice(at+[.29,.92,1.26,1.89][j],1.85,k,.093,.55,lead=True)
        if 1<bar<15:
            for i in range(8):
                t=np.arange(int(.17*rate))/rate
                v=sosfilt(butter(3,6200,fs=rate,btype='highpass',output='sos'),rng.normal(size=len(t)))
                st=int((at+i*.3125+.008)*rate)
                master[st:st+len(t)]+=(v*np.exp(-t*38)*(.014 if i%2 else .008))[:,None]
    mix=master.copy()
    for i in range(1,7):
        delay=int(rate*.233*i)
        mix[delay:]+=master[:-delay,::-1]*.22**(.76*i)
    t=np.arange(len(mix))/rate
    for ch in range(2):
        water=sosfilt(butter(3,1650,fs=rate,output='sos'),rng.normal(size=len(t)))
        mix[:,ch]+=water*.025*(.75+.48*np.cos(t*1.38+ch*.28))
    mix*=np.clip(np.minimum(t*4,(42.45-t)/2.5),0,1)[:,None]
    with wave.open(str(file),'wb') as out:
        out.setparams((2,2,rate,0,'NONE','NONE'))
        out.writeframes((np.tanh(mix*2.25)*28500).astype('<i2').tobytes())
