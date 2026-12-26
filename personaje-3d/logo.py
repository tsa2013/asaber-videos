import cairo,math
s=cairo.ImageSurface(cairo.FORMAT_ARGB32,512,512); c=cairo.Context(s)
def rr(x,y,w,h,r):
    c.new_sub_path()
    for a,b,q in ((x+w-r,y+r,-90),(x+w-r,y+h-r,0),(x+r,y+h-r,90),(x+r,y+r,180)): c.arc(a,b,r,math.radians(q),math.radians(q+90))
    c.close_path()
c.set_source_rgb(.137,.251,1); rr(56,70,400,300,86); c.fill(); c.move_to(150,360); c.line_to(130,455); c.line_to(232,365); c.fill()
c.select_font_face('Inter',0,1); c.set_font_size(300); e=c.text_extents('a'); c.set_source_rgb(1,.78,.10); c.move_to(256-e.width/2-e.x_bearing,220+e.height/2); c.show_text('a'); s.write_to_png('logo_pecho.png')
