# Planos "gráficos 2.0" del vídeo de los quitanieves. Todos son bucles de 150 fotogramas (5 s): sirven para cualquier duración de voz.
# python escena20.py <salida> --plano camion|hoja|arriba|turbo|cabezal --fmt H|V --frames 0-149 [--paso 1] [--pct 100] [--samples 48] [--nohumo]
import time
from camion20 import *
OUT=os.path.abspath(sys.argv[1]); os.makedirs(OUT,exist_ok=True); PL,FMT=a('--plano','camion'),a('--fmt','H'); NF,FPS=150,30; TT=NF/FPS; VEL=8.; LX=VEL*TT
TURBO=PL in('turbo','cabezal'); W_=2*math.pi/TT
rng=np.random.default_rng(11)
DX=.05; T1=tesela(800,400,DX,2.2,1,1.5); T2=tesela(800,400,DX,.35,2,1.3); T3=tesela(800,400,DX,.12,3,1.2); T4=tesela(800,400,DX,.7,4,1.4)
if __name__=='__main__':
    exec(open(os.path.dirname(os.path.abspath(__file__))+('/turbo20.py' if TURBO else '/marcha20.py')).read())
    exec(open(os.path.dirname(os.path.abspath(__file__))+'/bucle20.py').read())
