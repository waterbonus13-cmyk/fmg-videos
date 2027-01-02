import os, json, re, difflib, numpy as np, soundfile as sf, librosa, onnxruntime as ort
from transformers import AutoTokenizer
from faster_whisper import WhisperModel
# (scene, caption, spoken text, exaggeration)
L=[('a', 'Your car just died. Right on the railroad tracks.', 'Your car just died. Right on the railroad tracks.', 0.75),
('b', 'Then the bells start. A train is coming.', 'Then the bells start. A train is coming.', 0.75),
('c', 'You turn the key. Nothing.', 'You turn the key. Nothing.', 0.65),
('d', 'Stop. Forget the car. Get everyone out, now.', 'Stop. Forget the car. Get everyone out, now.', 0.75),
('e', 'Your instinct says, run away from the train.', 'Your instinct says, run away from the train.', 0.55),
('f', 'But when it hits your car, the wreck flies that way, right at you.', 'But when it hits your car, the wreck flies that way, right at you.', 0.65),
('g', 'So run toward the train, at an angle, away from the tracks.', 'So run toward the train, at an angle, away from the tracks.', 0.7),
('h', 'A freight train can need a mile or more to stop.', 'A freight train can need a mile or more to stop.', 0.55),
('i', 'It slams into your car, and it keeps going.', 'It slams into your car, and it keeps going.', 0.7),
('j', "But you're safe, because you ran the right way.", "But you're safe, because you ran the right way.", 0.65),
('k', 'Now find the blue and white sign at the crossing.', 'Now find the blue and white sign at the crossing.', 0.5),
('l', 'Call that number, and give the crossing ID. No sign? Call 911.', 'Call that number, and give the crossing I D. No sign? Call nine one one.', 0.55),
('m', 'That call can stop the next train.', 'That call can stop the next train.', 0.65),
('n', "And if the gates trap you while your car still runs, drive through. They're made to break.", "And if the gates trap you while your car still runs, drive through. They're made to break.", 0.55),
('o', 'Save this. Your next crossing could need it.', 'Save this. Your next crossing could need it.', 0.65)]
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
    if os.path.exists(f'/home/claude/rail/vo/l{i:02d}.wav'): meta.append([sc,cap]); continue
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

    sf.write(f'/home/claude/rail/vo/l{i:02d}.wav',w,24000); meta.append([sc,cap])
    print(i,round(best[0],2),round(len(w)/24000,2),best[2],flush=True)
json.dump(meta,open('/home/claude/rail/vo/lines.json','w'))
