import soundfile as sf, numpy as np, sys
a,sr=sf.read(sys.argv[1]); m=a.mean(1)
hop=int(0.1*sr)
n=len(m)//hop
r=np.array([np.sqrt((m[i*hop:(i+1)*hop]**2).mean()) for i in range(n)])
db=20*np.log10(r+1e-9)
line=''
for i in range(n):
    if i%10==0: line+=f'\n{i/10:5.1f} '
    v=db[i]; c=' ' if v<-50 else '.' if v<-40 else ':' if v<-32 else 'o' if v<-26 else 'O' if v<-20 else '#'
    line+=c
print(line)
print('peak',np.abs(a).max())
