"""Two canal lines weaving between the north and south bank viaducts.

All dimensions are metres relative to the canal centre. The local uses a
conductor rail, leaving the crossings free for the higher overhead line.
"""
from math import cos, pi


def _track(line, y):
    return line * 3.12 * cos(y*pi/34), (16.86 if line > 0 else 12.63) + .82*(y/62)**2


def _sweep(g, line, profile, points):
    """A single continuous section. Materials follow its counterclockwise edges."""
    size = len(profile)
    for k, y in enumerate(points):
        x, z = _track(line, y)
        p = g.points((x+dx, y, z+dz) for dx,dz,_ in profile)
        if not k:
            g.face('Iron', *range(p,p+size))
            continue
        for i, (_,_,mat) in enumerate(profile):
            j = (i+1)%size
            g.face(mat, p-size+i, p+i, p+j, p-size+j)
    g.face('Iron', *reversed(range(p,p+size)))


def _deck(g, line):
    # Facets of the girder form a dark trough between two strips of light.
    lamp = 'Window' if line < 0 else 'Mist'
    path = [-62.] + [i*1.7 for i in range(-36,37)] + [62.]
    _sweep(g, line, [
        (-.82,-.78,'Cobalt'), (.82,-.78,'Iron'), (1.13,-.42,'Slate'),
        (1.36,-.32,lamp), (1.46,-.32,'Brass'), (1.56,-.22,'Iron'),
        (1.56,.04,'Roof'), (1.52,.34,'Brass'), (1.34,.34,'Iron'),
        (1.34,0,'Basalt'), (-1.34,0,'Iron'), (-1.34,.34,'Brass'),
        (-1.52,.34,'Roof'), (-1.56,.04,'Iron'), (-1.56,-.22,'Brass'),
        (-1.46,-.32,lamp), (-1.36,-.32,'Slate'), (-1.13,-.42,'Iron')
    ], path)
    for side in (-1,1):
        u = .74*side
        _sweep(g, line, [(u-.065,.04,'Iron'), (u+.065,.04,'Iron'),
                         (u+.065,.21,'Marble'), (u-.065,.21,'Iron')], path)
    for i in range(-48,49):
        y = 1.275*i
        x,z = _track(line,y)
        g.box('Ash',x,y,z+.036,2.23,.21,.087)
        if i%4 == 0:
            for side in (-1,1):
                g.box('Bronze',x+1.51*side,y,z+.061,.183,.097,.566)


def _support(g, line, y):
    x,z = _track(line,y)
    side = 1 if x>0 else -1
    # The foot is an inset seam of the existing coping. Flare above the rail,
    # keeping both faces of the canal wall clear of feet and passing launches.
    def pier(levels):
        for k,(height,offset,w,d,mat) in enumerate(levels):
            p=g.points((side*offset+i*w,y+j*d,height) for i,j in
                       ((-.6,-1),(.6,-1),(1,-.67),(1,.67),(.6,1),(-.6,1),(-1,.67),(-1,-.67)))
            if k:
                g.strip(mat,p-8,8)
            else:
                g.face(mat,*reversed(range(p,p+8)))
        g.face(mat,*range(p,p+8))
    pier([(-3.84,5.019,.064,.81,'Basalt'), (1.33,5.019,.064,.81,'Basalt'),
          (2.51,4.578,.454,.645,'Iron'), (2.66,4.578,.454,.645,'Brass'),
          (3.24,4.578,.32,.495,'Roof'), (z-4.31,4.578,.32,.495,'Iron'),
          (z-3.93,4.578,.38,.53,'Roof'), (z-3.83,4.578,.38,.53,'Brass'),
          (z-1.59,4.578,.5,.58,'Iron')])
    # Paired splayed haunches and short compression pads under the web.
    end = abs(x)-1.03
    for sign in (-1,1):
        v = y+sign*.315
        g.beam('Iron',(side*4.56,v,z-4.16),(side*(end+.42),v,z-1.56),.208,7)
        g.beam('Bronze',(side*4.56,v,z-3.34),(side*(end+1.23),v,z-1.56),.074,6)
    g.box('Iron',side*(5.11+end)/2,y,z-1.34,5.11-end,1.275,.613,0,.105)
    g.box('Brass',side*(5.11+end)/2,y,z-1.57,5.15-end,1.297,.063)
    g.box('Cobalt',x,y,z-.921,1.594,.926,.331)
    g.box('Bronze',x,y,z-.87,1.67,.994,.068)
    for sign in (-1,1):
        g.box('Brass',side*4.578,y+sign*.495,(z-1.07)/2,.104,.046,z-7.53)


def _wire(g):
    # Hang the traction line from a sagging messenger between cantilever arms.
    for i in range(-7,8,2):
        y = i*8.5
        x,z = _track(1,y)
        s = 1 if x>0 else -1
        g.box('Iron',x+1.46*s,y,z+1.96,.139,.142,3.84)
        g.box('Brass',x+1.46*s,y,z+3.84,.189,.186,.271)
        g.box('Iron',x+.59*s,y,z+3.741,1.812,.128,.112)
        g.beam('Bronze',(x+1.46*s,y,z+2.83),(x+.42*s,y,z+3.74),.054,5)
        g.box('Ivory',x,y,z+3.611,.151,.154,.245)
    previous = None
    for i in range(-37,38):
        y = max(-62.,min(62.,i*1.7))
        x,z = _track(1,y)
        u = ((y+8.5)%17)/17
        top = (x,y,z+3.55-1.66*u*(1-u))
        bottom = (x,y,z+2.96)
        if previous:
            g.beam('Black',previous[0],top,.033,5)
            g.beam('Iron',previous[1],bottom,.024,5)
        if i%2 or i==0:
            g.beam('Bronze',top,bottom,.021,4)
        previous = top,bottom


def _portal(c, side):
    # Attach both ends to the existing viaduct at y=63.1. Its deck is 12.02 m up.
    g = c.g
    for line in (-1,1):
        x,z = _track(line,62)
        h = z+3.96
        g.box('Basalt',x,side*63.03,(12+h)*.5,4.21,2.96,h-12)
        g.box('Black',x,side*61.519,z+1.644,3.46,.117,3.535)
        for sign in (-1,1):
            g.box('Iron',x+sign*1.913,side*61.49,(h+12.02)*.5,.45,.528,h-12)
            g.box('Brass',x+sign*1.913,side*61.21,z+1.34,.079,.052,3.84)
        g.box('Roof',x,side*63,h,4.648,3.51,.46,0,.122)
        g.box('Brass',x,side*63,h-.13,4.696,3.56,.065)
        g.box('Window',x,side*61.32,h-.38,3.473,.168,.087)
        g.box('Iron',x,side*61.335,h+.381,2.834,.211,.62)
        c.words('NORTH' if side>0 else 'SOUTH',x,side*61.216,h+.376,
                0 if side>0 else pi,2.382,.361)


def build(c):
    """Add to the Canals batch inside water_city's existing CX transform."""
    for line in (-1,1):
        _deck(c.g,line)
        for i in (-5,-3,-1,1,3,5):
            _support(c.g,line,i*8.5)
    _wire(c.g)
    for side in (-1,1):
        _portal(c,side)
