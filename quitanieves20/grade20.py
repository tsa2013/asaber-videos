# Etalonaje de los planos 2.0 de nieve: halo de las luces, blancos limpios y algo fríos, viñeta suave y grano fino (distinto en cada fotograma).
# python grade20.py entrada.png salida.png [semilla]
import sys,numpy as np; from PIL import Image,ImageFilter
def grade(a,sem):
    h,w,_=a.shape; m=max(h,w); br=np.clip(a-.86,0,1)*4; im=Image.fromarray((np.clip(br,0,1)*255).astype('u1')); g=sum(np.asarray(im.filter(ImageFilter.GaussianBlur(m*k))).astype('f4')/255*p for k,p in((.004,.16),(.022,.13)))
    a=1-(1-a)*(1-np.clip(g,0,1)); l=(a@np.array([.2126,.7152,.0722],'f4'))[...,None]
    a=a*np.array([.972,.998,1.035],'f4'); a=a+(1-l)**2.2*np.array([-.022,-.004,.020],'f4'); a=np.clip(a,0,1); a=a*.62+(a*a*(3-2*a))*.38; l=(a@np.array([.2126,.7152,.0722],'f4'))[...,None]; a=l+(a-l)*1.14
    y,x=np.mgrid[-1:1:h*1j,-1:1:w*1j]; a*=(1-.20*np.clip((x**2*.8+y**2*.6)-.35,0,1))[...,None]; return a+np.random.default_rng(sem).normal(0,.006,(h,w,1))
if __name__=='__main__':
    a=np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype('f4')/255; Image.fromarray((np.clip(grade(a,int(sys.argv[3]) if len(sys.argv)>3 else 1),0,1)*255).astype('u1')).save(sys.argv[2])
