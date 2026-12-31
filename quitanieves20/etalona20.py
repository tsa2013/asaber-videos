# Une lo descargado y etalona: python etalona20.py <carpeta con */plano_FMT/NNNN.png> <salida>
import sys,os,glob,numpy as np; from PIL import Image; from multiprocessing import Pool
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from grade20 import grade
E_,S_=sys.argv[1],sys.argv[2]
def uno(p):
    d=os.path.basename(os.path.dirname(p)); n=os.path.basename(p); os.makedirs(f'{S_}/{d}',exist_ok=True); o=f'{S_}/{d}/{n}'
    if os.path.exists(o): return 0
    a=np.asarray(Image.open(p).convert('RGB')).astype('f4')/255; Image.fromarray((np.clip(grade(a,int(n[:4])),0,1)*255).astype('u1')).save(o,compress_level=2); return 1
if __name__=='__main__':
    L=sorted(glob.glob(E_+'/**/*.png',recursive=True))
    with Pool(4) as P: print(sum(P.map(uno,L,8)),'de',len(L))
