import os, json, re, difflib, numpy as np, soundfile as sf, librosa, onnxruntime as ort
from transformers import AutoTokenizer
from faster_whisper import WhisperModel
# (scene, caption, spoken text, exaggeration)
L=[('s1','Your car just slid into a snowbank.','Your car just slid into a snowbank.',0.75),('s1',"No houses. No lights. And it's ten degrees.","No houses. No lights. And it's ten degrees.",0.65),('walk','So you do what feels right. You walk for help.','So you do what feels right. You walk for help.',0.55),('white','Stop! In a whiteout, you can lose the road in minutes.','Stop! In a whiteout, you can lose the road in minutes.',0.75),('call','Stay with your car, and call 911.','Stay with your car, and call nine one one.',0.6),('engine',"It's freezing, so you start the engine.","It's freezing, so you start the engine.",0.55),('pipe','But snow is blocking your tailpipe,','But snow is blocking your tailpipe,',0.65),('pipe','and a deadly gas is filling the car.','and a deadly gas is filling the car.',0.75),('clear','So clear that pipe first.','So clear that pipe first.',0.55),('run','Then run the engine just ten minutes an hour, with a window cracked.','Then run the engine just ten minutes an hour, with a window cracked.',0.5),('unseen',"Now you're warm. But nobody can see you.","Now you're warm. But nobody can see you.",0.65),('flag','So tie something bright to your antenna,','So tie something bright to your antenna,',0.55),('flag','and turn on your dome light while the engine runs.','and turn on your dome light while the engine runs.',0.5),('plow','Hours later, an orange light cuts through the snow.','Hours later, an orange light cuts through the snow.',0.65),('home',"The plow stops. You're going home!","The plow stops. You're going home!",0.7),('end',"Save this. Winter doesn't give warnings.","Save this. Winter doesn't give warnings.",0.65)]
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
NUM={'911':'nine one one','10':'ten','1':'one','2':'two','3':'three','4':'four','48':'forty eight'}
def norm(s): return [NUM.get(w,w) for w in re.findall(r"[a-z0-9']+",s.lower())]
meta=[]
for i,(sc,cap,txt,ex) in enumerate(L):
    if os.path.exists(f'/home/claude/snow/vo/l{i:02d}.wav'): meta.append([sc,cap]); continue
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

    sf.write(f'/home/claude/snow/vo/l{i:02d}.wav',w,24000); meta.append([sc,cap])
    print(i,round(best[0],2),round(len(w)/24000,2),best[2],flush=True)
json.dump(meta,open('/home/claude/snow/vo/lines.json','w'))
