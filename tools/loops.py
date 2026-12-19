"""One-mesh shapes on top of forge.py.
In the x-z plane, front is -y:  run (frames, seals), slab (plate with an opening), bar (bent round bars), turned, loft, oval, rr
In any frame (tilted screens):  frame / flat / upright give the frame, then plate, housing; tube (cables), bez (curves), grille (slotted plate)"""
import math, os, sys
import bmesh
from mathutils import Matrix, Vector
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from forge import Forge, thin_out

def rr(x0,x1,z0,z1,r,n=4):
    """rounded rectangle, counter-clockwise seen from the front, always 4*(n+1) points"""
    out=[]
    for cx,cz,a in ((x1-r,z0+r,-90),(x1-r,z1-r,0),(x0+r,z1-r,90),(x0+r,z0+r,180)):
        out+=[(cx+r*math.cos(math.radians(a+90*i/n)),cz+r*math.sin(math.radians(a+90*i/n))) for i in range(n+1)]
    return out

def slab(f,name,group,outer,hole,y,bevel=.02):
    """a plate with a window cut through it: one closed mesh"""
    bm=bmesh.new(); R={(k,s):[bm.verts.new((x,yy,z)) for x,z in P] for k,P in(('o',outer),('h',hole)) if P for s,yy in enumerate(y)}; n=len(outer)
    for i in range(n):
        j=(i+1)%n; bm.faces.new((R['o',0][i],R['o',0][j],R['o',1][j],R['o',1][i]))
        if hole:
            bm.faces.new((R['h',0][i],R['h',1][i],R['h',1][j],R['h',0][j]))
            for s in (0,1): bm.faces.new((R['o',s][i],R['h',s][i],R['h',s][j],R['o',s][j]))
    if not hole: bm.faces.new(R['o',0]); bm.faces.new(R['o',1])
    return f.finish(bm,name,group,bevel,1)

def run(f,name,group,path,profile,closed=True,bevel=.01):
    """carry an outline (outward from the path, depth y) along a path in x-z with true mitred corners"""
    n=len(path); P=[Vector(p) for p in path]; bm=bmesh.new(); rings=[]
    for i in range(n):
        a=(P[i]-P[i-1]).normalized() if closed or i else None; b=(P[(i+1)%n]-P[i]).normalized() if closed or i<n-1 else None; a=a or b; b=b or a
        na,nb=Vector((a.y,-a.x)),Vector((b.y,-b.x)); m=(na+nb).normalized(); m=m/max(.2,m.dot(na))
        rings.append([bm.verts.new((P[i].x+m.x*o,y,P[i].y+m.y*o)) for o,y in profile])
    k=len(profile)
    for i in range(n if closed else n-1):
        A,B=rings[i],rings[(i+1)%n]
        for q in range(k): bm.faces.new((A[q],A[(q+1)%k],B[(q+1)%k],B[q]))
    if not closed: bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    return f.finish(bm,name,group,bevel,1)

def bar(f,name,group,points,radius,bend=.12,steps=None,sides=None,flat=1):
    """a bent round bar through 3D points; flat < 1 squashes it"""
    steps,sides=steps or f.steps(bend,.25),sides or f.steps(radius)
    P=[Vector(p) for p in points]; L=[P[0]]
    for a,b,c in zip(P,P[1:],P[2:]):
        u,v=(a-b).normalized(),(c-b).normalized(); s,e=b+u*bend,b+v*bend
        for i in range(steps+1): t=i/steps; L.append(s*(1-t)**2+b*2*t*(1-t)+e*t*t)
    L.append(P[-1]); bm=bmesh.new(); rings=[]; d0=(L[1]-L[0]).normalized(); x=d0.orthogonal().normalized()
    for i,p in enumerate(L):
        d=((L[min(i+1,len(L)-1)]-p).normalized()+(p-L[max(i-1,0)]).normalized()).normalized(); x=(x-d*x.dot(d)).normalized(); w=d.cross(x)
        rings.append([bm.verts.new(p+x*radius*math.cos(2*math.pi*k/sides)+w*radius*flat*math.sin(2*math.pi*k/sides)) for k in range(sides)])
    for A,B in zip(rings,rings[1:]):
        for k in range(sides): bm.faces.new((A[k],A[(k+1)%sides],B[(k+1)%sides],B[k]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1]); return f.finish(bm,name,group,0)

def turned(f,name,group,at,profile,way='-y',segments=None):
    """a lathe part that points out of the wall: profile = (radius, how far out)"""
    o=f.lathe(name,group,(0,0),profile,segments); o.data.transform(Matrix.Translation(at)@Matrix.Rotation(math.radians(90 if way=='-y' else -90),4,'X')); return o

def screw(f,group,at,way='-y',r=.035):
    return turned(f,'Screw',group,at,[(r,-.02),(r,.008),(r*.7,.02),(0,.022)],way,9)

def loft(f,name,group,rings,bevel=0):
    """skin over a list of equal rings of 3D points, both ends closed: one mesh"""
    bm=bmesh.new(); R=[[bm.verts.new(p) for p in r] for r in rings]; n=len(R[0])
    for A,B in zip(R,R[1:]):
        for k in range(n): bm.faces.new((A[k],A[(k+1)%n],B[(k+1)%n],B[k]))
    bm.faces.new(R[0]); bm.faces.new(R[-1]); o=f.finish(bm,name,group,bevel); c=bmesh.new(); c.from_mesh(o.data)
    if c.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(c,faces=c.faces); c.to_mesh(o.data)
    return o

def oval(c,u,v,a,b,n=20,p=2.6):
    """a soft rectangle around c in the plane u, v"""
    out=[]
    for k in range(n):
        t=2*math.pi*k/n; x,y=math.cos(t),math.sin(t); out.append(Vector(c)+Vector(u)*a*math.copysign(abs(x)**(2/p),x)+Vector(v)*b*math.copysign(abs(y)**(2/p),y))
    return out


# ---- shapes in a frame of their own: u to the right, v up, and out of the surface along the axis
def frame(origin, right, up):
    r, u = Vector(right).normalized(), Vector(up).normalized()
    n = r.cross(u)
    return Matrix.Translation(origin) @ Matrix((r, u, n)).transposed().to_4x4()

def flat(x,y,z=0):
    """lies on the counter: u = x, v = y, axis up"""
    return frame((x,y,z),(1,0,0),(0,1,0))

def upright(x,y,z,lean=0):
    """faces the front (-y), its top leaning back by `lean` radians: screens, panels, labels"""
    return frame((x,y,z),(1,0,0),(0,math.sin(lean),math.cos(lean)))

def housing(f, name, group, m, rings, seg=None):
    """A moulded body skinned over rounded rectangles in the frame m: monitor shells, printers, grips, spouts.
    rings = (centre u, centre v, width, height, corner radius, height along the axis). Both ends closed
    flat."""
    if not seg:
        r, small = max((q[4], min(q[2], q[3])) for q in rings)
        seg = f.steps(r, .25) if r < .4 * small else max(2, f.steps(r, .25))      # a whole round end needs more than a corner
    bm, all_rings = bmesh.new(), []
    for cu, cv, w, h, r, d in rings:
        r = max(min(r, w / 2 - 1e-4, h / 2 - 1e-4), 1e-4)
        ring = []
        for sx, sy, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for i in range(seg + 1):
                a = math.radians(start + 90 * i / seg)
                ring.append(bm.verts.new(m @ Vector((cu + sx * (w / 2 - r) + r * math.cos(a), cv + sy * (h / 2 - r) + r * math.sin(a), d))))
        all_rings.append(ring)
    n = len(all_rings[0])
    for a, b in zip(all_rings, all_rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(all_rings[0][::-1])
    bm.faces.new(all_rings[-1])
    return f.finish(bm, name, group, 0)

def plate(f, name, group, m, w, h, r, d0, d1, b=.02, at=(0, 0), seg=None, back=None):
    """Rounded plate w x h with corner radius r, from d0 to d1 along the frame's axis, with rounded rims (b front, back). Screens, lids,
    panels, keys, feet. This is what makes a product look moulded: use it wherever a raw box would do."""
    back = b if back is None else back
    def rim(b):
        n = f.steps(b, .25, 1) if b else 0
        return [(1 - math.sin(a), 1 - math.cos(a)) for a in [math.pi / 2 * i / n for i in range(n + 1)]] if n else [(0, 0)]
    rings = [(*at, w - 2 * back * k, h - 2 * back * k, r - back * k, d0 + back * q) for k, q in rim(back)]
    rings += [(*at, w - 2 * b * k, h - 2 * b * k, r - b * k, d1 - b * q) for k, q in rim(b)[::-1]]
    return housing(f, name, group, m, rings, seg)

def tube(f, name, group, points, radius, sides=None, steps=8):
    """A cable through the points (Catmull-Rom), with rings only where it bends. Both ends must end inside something."""
    p = [Vector(q) for q in points]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    line = []
    for i in range(1, len(p) - 2):
        for s in range(steps):
            t = s / steps
            line.append(.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2 + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    line, sides = thin_out(line + [p[-2]], f.pixel), sides or f.steps(radius, 1, 1)
    bm, rings, side = bmesh.new(), [], Vector((0, 0, 1))
    for i, at in enumerate(line):
        way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        u = way.cross(side).normalized() if abs(way.dot(side)) < .97 else way.cross(Vector((1, 0, 0))).normalized()
        v = u.cross(way)
        side = v if v.z >= 0 else -v
        rings.append([bm.verts.new(at + radius * (u * math.cos(a) + v * math.sin(a))) for a in [2 * math.pi * k / sides for k in range(sides)]])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    o = f.finish(bm, name, group, 0)
    if radius < .03:
        o['round'] = 1
    return o

def bez(*c, n=7):
    """Points on a curve from c0 to c2 that pulls toward c1. For arms, receipts, curved outlines."""
    a, b, d = [Vector(q) for q in c]
    return [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * d) for t in [i / n for i in range(n + 1)]]

def grille(f,name,group,m,w,h,d0,d1,cols,rows,rim=.06,gap=.5,bevel=0):
    """A plate with cols x rows real slots, ONE mesh. gap = open share of each cell, one number or (across, up). Drip trays, vents, floor grids."""
    across,up=gap if isinstance(gap,tuple) else (gap,gap)
    def cuts(size,count,gap):
        out=[-size/2]; cell=(size-2*rim)/count
        for i in range(count): a=-size/2+rim+cell*i; out+=[a+cell*(1-gap)/2,a+cell*(1+gap)/2]
        return out+[size/2]
    U,V=cuts(w,cols,across),cuts(h,rows,up); bm=bmesh.new(); P={}
    at=lambda i,j,d: P.setdefault((i,j,d),None) or P.__setitem__((i,j,d),bm.verts.new(m@Vector((U[i],V[j],d)))) or P[i,j,d]
    hole=lambda i,j: 0<=i<len(U)-1 and 0<=j<len(V)-1 and i%2 and j%2
    solid=lambda i,j: 0<=i<len(U)-1 and 0<=j<len(V)-1 and not hole(i,j)
    for i in range(len(U)-1):
        for j in range(len(V)-1):
            if not solid(i,j): continue
            bm.faces.new([at(*q,d1) for q in((i,j),(i+1,j),(i+1,j+1),(i,j+1))]); bm.faces.new([at(*q,d0) for q in((i,j+1),(i+1,j+1),(i+1,j),(i,j))])
            for (a,b),(x,y) in ((((i,j),(i+1,j)),(0,-1)),(((i+1,j),(i+1,j+1)),(1,0)),(((i+1,j+1),(i,j+1)),(0,1)),(((i,j+1),(i,j)),(-1,0))):
                if not solid(i+x,j+y): bm.faces.new((at(*a,d0),at(*b,d0),at(*b,d1),at(*a,d1)))
    return f.finish(bm,name,group,bevel,1)
