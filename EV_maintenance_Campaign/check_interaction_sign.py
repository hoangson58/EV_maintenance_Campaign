"""Sign of pair interactions in welfare and in RMB (Remark 1, math draft)."""
from common import ROOT, Data, np
from oracle_v2 import equilibrium
from evaluate_v2 import cost_components
a=Data(); m=np.load(ROOT / "tables_saa/saa_mean.npz"); K,q=m["keys"],m["Q_z"]
rng=np.random.default_rng(1); P=K[rng.choice(len(K),60,replace=False)]
D=np.load(ROOT / "tables_saa/scenarios.npz")["demand"][3][24:48]; M=a.margin168[24:48]
C=np.broadcast_to(a.capacity,D.shape)
base=equilibrium(D,C,a.distance,a.cand,tol=1e-10)
def f(S):
    c=C.copy(); c[:,list(S)]-=q[list(S)]
    s=equilibrium(D,c,a.distance,a.cand,mu0=base["mu"],tol=1e-8); assert s["converged"]
    p,w=cost_components(base,s,M); return base["W"]-s["W"],p@w,p*w
one={z:f((z,)) for z in set(P.ravel())}
W=[];R=[];C4=[]
for j,k in P:
    x=f((j,k)); W.append(x[0]-one[j][0]-one[k][0]); R.append(x[1]-one[j][1]-one[k][1]); C4.append(x[2]-one[j][2]-one[k][2])
W,R=np.array(W),np.array(R); C4=np.array(C4)
print("welfare I min",W.min(),"n",W.size,"RMB I min",R.min(),"share RMB<-0.01",(R<-.01).mean())
neg=R<-.01; print("components on negative-RMB cells (margin,outside,wait,detour) sum",C4[neg].sum(0),"all",C4.reshape(-1,4).sum(0))
