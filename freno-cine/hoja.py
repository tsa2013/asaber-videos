import sys,glob; from PIL import Image
L=sorted(glob.glob(sys.argv[1]+'/f*.png')); n=int(sys.argv[3]); w=int(sys.argv[4]); a=[Image.open(f).convert('RGB') for f in L]; h=int(w*16/9); W=Image.new('RGB',(n*w,h*((len(a)+n-1)//n)))
for i,x in enumerate(a): W.paste(x.resize((w,h)),(i%n*w,i//n*h))
W.save(sys.argv[2])
