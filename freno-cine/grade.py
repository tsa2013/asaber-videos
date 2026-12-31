# etalonaje: halo de las luces, sombras frías / luces cálidas, viñeta y grano fino
import sys,numpy as np; from PIL import Image,ImageFilter
a=np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype('f4')/255; h,w,_=a.shape
br=np.clip(a-.78,0,1)*3; g=sum(np.asarray(Image.fromarray((np.clip(br,0,1)*255).astype('u1')).filter(ImageFilter.GaussianBlur(w*k))).astype('f4')/255*p for k,p in((.006,.35),(.03,.3)))
a=1-(1-a)*(1-np.clip(g,0,1)); l=(a@[.2126,.7152,.0722])[...,None]
a=a+(1-l)**2.2*np.array([-.030,-.004,.022])+l**1.4*np.array([.030,.008,-.035]); a=np.clip(a,0,1)
a=a*.55+(a*a*(3-2*a))*.45; l=(a@[.2126,.7152,.0722])[...,None]; a=l+(a-l)*1.12
y,x=np.mgrid[-1:1:h*1j,-1:1:w*1j]; a*=(1-.42*np.clip((x**2*.8+y**2*.75)-.25,0,1))[...,None]
a+=np.random.default_rng(int(''.join(c for c in sys.argv[1].split('/')[-1] if c.isdigit()) or 1)).normal(0,.008,(h,w,1)); Image.fromarray((np.clip(a,0,1)*255).astype('u1')).save(sys.argv[2],quality=95)
