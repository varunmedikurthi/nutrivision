"""Step 3d - train the classifier again with the plate pictures from steps 3b and 3c, then run step 4."""
import os,json; os.environ["TF_CPP_MIN_LOG_LEVEL"]="3"
import numpy as np, tensorflow as tf; from classes import *
C=os.environ.get('CACHE','../../cache')+'/'; K=tf.keras; S=np.load(C+'split.npz'); P=np.load(C+'pooled.npy'); y,tr,va,te,o=S['y'],S['tr'],S['va'],S['te'],S['origin']; n=175
z=np.load(C+'plate.npz'); rng=np.random.default_rng(0); q=rng.permutation(len(z['y'])); pv,pt=q[:2000],q[2000:]
Y=np.eye(n,dtype='f')
R=np.load(C+'real.npz'); U=np.full(n,1/(n-1),'f'); U[CLASSES.index(NOT_FOOD)]=0
YR=np.where((R['y']<0)[:,None],U,Y[np.maximum(R['y'],0)]*.9+.1/n); gs=np.unique(R['g']); fold=dict(zip(gs,np.random.default_rng(1).integers(0,4,len(gs)))); F=np.array([fold[a] for a in R['g']])
def fit(mask,w,eps=12):
    K.utils.set_random_seed(3); X=np.concatenate([P[tr],z['P'][pt],R['P'][mask]]); T=np.concatenate([Y[y[tr]]*.9+.1/n,Y[z['y'][pt]]*.9+.1/n,YR[mask]]).astype('f')
    l=np.concatenate([y[tr],z['y'][pt]]); c=np.bincount(l,minlength=n); cw=np.clip((c.mean()/np.maximum(c,1))**.5,.4,3); sw=np.concatenate([cw[l],np.full(mask.sum(),w)*np.where(R['y'][mask]<0,.6,1)])
    h=K.Sequential([K.Input((1280,)),K.layers.Dropout(.3),K.layers.Dense(n,kernel_regularizer=K.regularizers.l2(2e-5))]); h.compile(K.optimizers.Adam(K.optimizers.schedules.CosineDecay(2e-3,eps*(len(X)//256+1))),K.losses.CategoricalCrossentropy(from_logits=True)); h.fit(X,T,256,eps,0,sample_weight=sw); return h.layers[-1].get_weights()
W,b=fit(np.ones(len(F),bool),3,14); np.savez(C+'head.npz',W,b); np.save(C+'val_logits.npy',P[va]@W+b); np.save(C+'test_logits.npy',P[te]@W+b)
print('test accuracy',((P[te]@W+b).argmax(1)==y[te]).mean())
