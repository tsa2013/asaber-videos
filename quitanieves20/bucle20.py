# bucle de render
x,y=map(int,a('--frames','0-149').split('-'))
for f in range(x,y+1,int(a('--paso','1'))):
    fn=f'{OUT}/{f+1:04d}.png'
    if os.path.exists(fn): continue
    t0=time.time(); pon(f); t1=time.time(); sc.render.filepath=fn; bpy.ops.render.render(write_still=True); print('frame',f,round(t1-t0,1),round(time.time()-t1,1),flush=True)
