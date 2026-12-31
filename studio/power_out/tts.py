import os, json, re, difflib, numpy as np, soundfile as sf, librosa, onnxruntime as ort
from transformers import AutoTokenizer
from faster_whisper import WhisperModel
# (scene, caption, spoken text, exaggeration)
L=[('hook',"Your power just went out.","Your power just went out!",.75),
('hook',"One mistake tonight could kill you.","One mistake tonight... could kill you.",.7),
('hook',"It's number four.","And it's number four.",.65),
('dolly',"Here's what to do in your first minute.","So here's what to do, in your very first minute.",.55),
('light',"One. Grab a flashlight.","Step one. Grab a flashlight.",.55),
('light',"Not a candle.","Please, not a candle.",.65),
('light',"An open flame in the dark can start a fire.","An open flame in the dark can easily start a fire.",.5),
('fridge',"Two. Keep the fridge closed.","Step two. Keep that fridge closed.",.6),
('fridge',"Unopened, food stays cold about four hours.","If you don't open it, food stays cold for about four hours.",.45),
('fridge',"A full freezer, about forty eight.","A full freezer? About forty eight hours.",.55),
('plug',"Three. Unplug your electronics.","Step three. Unplug your electronics.",.55),
('plug',"When power comes back,","Because when the power comes back,",.55),
('plug',"a surge can fry them.","a sudden surge can fry them.",.7),
('gen',"Four. This is the deadly one.","Now, step four. This is the deadly one.",.75),
('gen',"Never run a generator inside, or in a garage.","Never, ever run a generator inside your home, or in a garage.",.75),
('gen',"It gives off carbon monoxide,","It gives off carbon monoxide.",.55),
('gen',"a gas you can't see or smell.","A gas you can't see, and you can't smell.",.6),
('gen',"Outdoors only, away from windows.","Keep it outdoors only, far away from windows.",.55),
('recap',"Flashlight. Fridge shut. Unplug.","So remember. Flashlight. Fridge shut. Unplug.",.55),
('recap',"Generator outside.","And the generator stays outside.",.55),
('recap',"Save this now, because next time,","Save this video now, because next time,",.6)]
o=ort.SessionOptions(); o.intra_op_num_threads=2
S=lambda n: ort.InferenceSession(f'onnx/{n}.onnx',o,providers=['CPUExecutionProvider'])
enc,emb,lm,dec=S('speech_encoder'),S('embed_tokens'),S('language_model_q4'),S('conditional_decoder')
tok=AutoTokenizer.from_pretrained('.')
ref=librosa.load('default_voice.wav',sr=24000)[0][None].astype(np.float32)
cond,ptok,xvec,pfeat=enc.run(None,{'audio_values':ref})
def say(text,ex):
    ids=tok(text,return_tensors='np')['input_ids'].astype(np.int64)
    pos=np.where(ids>=6561,0,np.arange(ids.shape[1])[None]-1)
    e=emb.run(None,{'input_ids':ids,'position_ids':pos,'exaggeration':np.array([ex],np.float32)})[0]
    x=np.concatenate((cond,e),1); past={f'past_key_values.{l}.{k}':np.zeros([1,16,0,64],np.float32) for l in range(30) for k in('key','value')}
    mask=np.ones((1,x.shape[1]),np.int64); gen=np.array([[6561]],np.int64)
    for i in range(320):
        logits,*pres=lm.run(None,dict(inputs_embeds=x,attention_mask=mask,**past))
        s=logits[:,-1,:].copy(); v=np.take_along_axis(s,gen,1); np.put_along_axis(s,gen,np.where(v<0,v*1.2,v/1.2),1)
        nx=np.argmax(s,-1,keepdims=True).astype(np.int64); gen=np.concatenate((gen,nx),1)
        if nx[0,0]==6562: break
        x=emb.run(None,{'input_ids':nx,'position_ids':np.array([[i+1]],np.int64),'exaggeration':np.array([ex],np.float32)})[0]
        mask=np.concatenate((mask,np.ones((1,1),np.int64)),1); past=dict(zip(past,pres))
    st=np.concatenate([ptok,gen[:,1:-1]],1)
    return np.squeeze(dec.run(None,{'speech_tokens':st,'speaker_embeddings':xvec,'speaker_features':pfeat})[0],0)

asr=WhisperModel('base.en',device='cpu',compute_type='int8',cpu_threads=2)
NUM={'1':'one','2':'two','3':'three','4':'four','48':'forty eight'}
def norm(s): return [NUM.get(w,w) for w in re.findall(r"[a-z0-9']+",s.lower())]
meta=[]
for i,(sc,cap,txt,ex) in enumerate(L):
    if os.path.exists(f'l{i:02d}.wav'): meta.append([sc,cap]); continue
    best=None
    for k,e in enumerate((ex,ex-.1,ex+.08,.5,.35)):
        w=say(txt,e); w16=librosa.resample(w,orig_sr=24000,target_sr=16000)
        heard=' '.join(s.text for s in asr.transcribe(w16,language='en')[0])
        sc_=difflib.SequenceMatcher(None,' '.join(norm(txt)),' '.join(norm(heard))).ratio()
        extra=len(norm(heard))-len(norm(txt))
        sc_-=max(0,extra)*.05
        if best is None or sc_>best[0]: best=(sc_,w,heard)
        if sc_>.93: break
    w=best[1]; nz=np.flatnonzero(np.abs(w)>.01); w=w[max(0,nz[0]-700):nz[-1]+2000]
    f=min(len(w),600); w[-f:]*=np.linspace(1,0,f); w[:200]*=np.linspace(0,1,200)

    sf.write(f'l{i:02d}.wav',w,24000); meta.append([sc,cap])
    print(i,round(best[0],2),round(len(w)/24000,2),best[2],flush=True)
json.dump(meta,open('lines.json','w'))
