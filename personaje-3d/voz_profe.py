# Voz de siempre (Álvaro con final reforzado) con pausas propias para que dé tiempo a andar entre pieza y pieza.
import sys; sys.path[:0]=['/home/user/stub','/mnt/project-files/pipeline/src']
import voz_dibujos as V, guion_profe as G
PAUSA={'por dentro.':1.0,'una chispa,':0.2,'de golpe.':1.0,'el pistón.':0.65,'aquí abajo,':0.45,'en giro.':0.75}
o=V.pausa_tras
V.pausa_tras=lambda t: next((v for k,v in PAUSA.items() if t.strip().endswith(k)),o(t))
i=V.sintetiza(G.PLANOS,voz=sys.argv[1] if len(sys.argv)>1 else V.VOZ_DEF,salida='build/voz')
print(i['dur']); [print(p) for p in i['planos']]
