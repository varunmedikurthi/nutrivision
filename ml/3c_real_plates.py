"""Step 3c - dishes cut out of real thali photos and labelled by hand (plate_labels.json).

Photos: the "thali" folder of snow3751/Indian_food_images on Hugging Face, saved in DATA/thali. "unknown_food" marks foods the
model has no class for, such as papad and pickle; training on them teaches it to be unsure instead of guessing.
"""
import os,sys,json,random,importlib; os.environ.update(TF_CPP_MIN_LOG_LEVEL='3',**{k:os.environ.get(k,v) for k,v in dict(DATA='../../data',CACHE='../../cache').items()});
import numpy as np,tensorflow as tf; from PIL import Image,ImageOps,ImageEnhance; from classes import CLASSES
A=json.load(open('plate_labels.json')); C=[(os.environ['DATA']+'/thali/'+a['photo'],a['box'],0) for a in A]; L={i:a['label'] for i,a in enumerate(A)}; r=random.Random(5); V=14; X=[];y=[];g=[];cache={}
for i,l in L.items():
    f,b,_=C[i]
    if f not in cache: cache={f:ImageOps.exif_transpose(Image.open(f)).convert('RGB')}
    im=cache[f]; W,H=im.size; w,h=(b[2]-b[0])*W,(b[3]-b[1])*H
    for v in range(V):
        s=r.uniform(.72,1.15) if v else 1.06; cx=(b[0]+b[2])/2*W+(r.uniform(-.08,.08)*w if v else 0); cy=(b[1]+b[3])/2*H+(r.uniform(-.08,.08)*h if v else 0)
        c=im.crop((int(max(0,cx-w*s/2)),int(max(0,cy-h*s/2)),int(min(W,cx+w*s/2)),int(min(H,cy+h*s/2))))
        c=ImageOps.fit(c,(224,224),Image.BILINEAR) if r.random()<.5 else c.resize((224,224),Image.BILINEAR)
        if v:
            if r.random()<.5: c=ImageOps.mirror(c)
            if r.random()<.4: c=c.rotate(r.choice([90,180,270]))
            if r.random()<.3: n=r.choice([50,80,120]); c=c.resize((n,n)).resize((224,224),Image.BILINEAR)
            for E in (ImageEnhance.Brightness,ImageEnhance.Contrast,ImageEnhance.Color): c=E(c).enhance(r.uniform(.7,1.35))
        X.append(np.asarray(c,np.uint8)); y.append(-1 if l=='unknown_food' else CLASSES.index(l)); g.append(hash(f)%10**9)
b=tf.keras.applications.EfficientNetV2B0(include_top=False,input_shape=(224,224,3),pooling='avg'); fn=tf.function(lambda x:b(x,training=False),input_signature=[tf.TensorSpec([None,224,224,3])])
np.savez(os.environ['CACHE']+'/real.npz',P=np.concatenate([fn(np.stack(X[i:i+64]).astype('f')).numpy() for i in range(0,len(X),64)]),y=np.array(y),g=np.array(g)); print(len(X))
