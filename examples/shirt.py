"""blender -b --factory-startup -P shirt.py -- OUTDIR      a staff shirt on a wooden hanger on a short rail

Clothes that look like clothes: cut flat like real cloth, dropped onto the hanger by the cloth simulation, frozen, thinned, given a
thickness. Hand-shaped ones looked like bottles. Change `seed` for other folds. Give it a double-sided material in the engine."""
import math, os, random, sys
import bmesh, bpy
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from loops import Forge, bar

f = Forge('shirt', sys.argv[sys.argv.index('--') + 1], res=1024)
H = 5      # height of the rail

def shirt(seed,S):
    """a short-sleeved staff shirt cut as cloth and dropped onto its hanger by simulation; returns points and faces"""
    random.seed(seed+20); C,Rw=16,19; arm=13; pin=[]; neck={}; V=[]; F=[]; key={}
    def w(z): return .66+.03*max(0,-z-1.2)/1.2
    def top(u,front): a=abs(u); return -.20*a-(0 if a>.30 else ((.30-a)/.30)**.6*(.26 if front else .07))
    def pt(u,r,sd):
        t=r/Rw; zt=top(u,sd<0); z=-1.95+(zt+1.95)*t; return (u*w(z),z)
    def add(x,y,z):
        k=(round(x,4),round(y,4),round(z,4))
        if k not in key: key[k]=len(V); V.append((x,y,z))
        return key[k]
    for sd in (-1,1):
        G={}
        for r in range(Rw+1):
            for c in range(C+1):
                u=c/C*2-1; x,z=pt(u,r,sd); seam=abs(u)>.999 and r<=arm or r==Rw and abs(u)>=.30
                G[r,c]=add(x,0 if seam else sd*.10*min(1,(1-abs(u))*6+.25),z)
        pin+=[G[Rw,c] for c in range(C+1)]; neck[sd]=[G[Rw,c] for c in range(C+1) if abs(c/C*2-1)<=.376]
        for r in range(Rw):
            for c in range(C): F.append((G[r,c],G[r,c+1],G[r+1,c+1],G[r+1,c]) if sd<0 else (G[r,c],G[r+1,c],G[r+1,c+1],G[r,c+1]))
        for s,c in ((-1,0),(1,C)):                                    # sleeves carry on from the body's side, out and down
            L=5; H={}
            for r in range(arm,Rw+1):
                q=(r-arm)/(Rw-arm); x0,z0=pt(s,r,sd); H[r,0]=G[r,c]
                for k in range(1,L+1): e=k/L; H[r,k]=add(x0+s*.40*e,0 if r in(arm,Rw) else sd*.10*math.sin(math.pi*q)**.5,z0-(.40+.10*(1-q))*e)
            for r in range(arm,Rw):
                for k in range(L): f4=(H[r,k],H[r,k+1],H[r+1,k+1],H[r+1,k]); F.append(f4 if (s>0)==(sd<0) else f4[::-1])
    me=bpy.data.meshes.new('cut'); me.from_pydata([(x,y+random.uniform(-.004,.004),z+S) for x,y,z in V],[],F); o=bpy.data.objects.new('cut',me); sc=bpy.context.scene; sc.collection.objects.link(o)
    hb=bmesh.new(); pts=[(-.60,-.30),(-.45,-.205),(-.2,-.10),(0,-.045),(.2,-.10),(.45,-.205),(.60,-.30)]; rings=[[hb.verts.new((x+.0,.085*math.cos(a),S+z-.05+.05*math.sin(a))) for a in [2*math.pi*k/12 for k in range(12)]] for x,z in pts]
    for A,B in zip(rings,rings[1:]):
        for k in range(12): hb.faces.new((A[k],A[(k+1)%12],B[(k+1)%12],B[k]))
    hb.faces.new(rings[0]); hb.faces.new(rings[-1]); hb.normal_update(); bmesh.ops.recalc_face_normals(hb,faces=hb.faces); hm=bpy.data.meshes.new('h'); hb.to_mesh(hm); h=bpy.data.objects.new('h',hm); sc.collection.objects.link(h); h.modifiers.new('c','COLLISION'); h.collision.thickness_outer=.012; h.collision.cloth_friction=40
    g=o.vertex_groups.new(name='pin'); g.add(list(set(pin)),1,'REPLACE'); m=o.modifiers.new('cloth','CLOTH'); m.settings.vertex_group_mass='pin'; q=m.settings; q.quality=8; q.mass=.35; q.tension_stiffness=q.compression_stiffness=18; q.shear_stiffness=6; q.bending_stiffness=.12; q.air_damping=2; m.collision_settings.collision_quality=3; m.collision_settings.distance_min=.012; m.collision_settings.use_self_collision=True; m.collision_settings.self_distance_min=.012
    m.point_cache.frame_start,m.point_cache.frame_end=1,70
    for fr in range(1,71): sc.frame_set(fr)
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); P=[tuple(v.co) for v in ev.vertices]; lo=min(p[2] for p in P); print('SHIRT',seed,'lowest',round(lo,2),'width',round(max(p[0] for p in P)-min(p[0] for p in P),2),'depth',round(max(p[1] for p in P)-min(p[1] for p in P),2))
    bpy.data.objects.remove(o); bpy.data.objects.remove(h); sc.frame_set(1); return P,F,neck[-1]+neck[1][::-1][1:-1]

def vest(x,seed):
    S=H-.42; P,F,ring=shirt(seed,S); bm=bmesh.new(); vs=[bm.verts.new(p) for p in P]; [bm.faces.new([vs[i] for i in q]) for q in F]; bm.normal_update()
    tmp=bpy.data.meshes.new('t'); bm.to_mesh(tmp); o=bpy.data.objects.new('t',tmp); bpy.context.scene.collection.objects.link(o)
    d=o.modifiers.new('d','SMOOTH'); d.factor=.5; d.iterations=2; t=o.modifiers.new('s','SOLIDIFY'); t.thickness=.020; t.offset=1; t.use_even_offset=False; e=o.modifiers.new("b","BEVEL"); e.width=.008; e.segments=1; e.limit_method="ANGLE"; e.angle_limit=1.0
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); bm=bmesh.new(); bm.from_mesh(ev); bpy.data.objects.remove(o)
    O=[f.finish(bm,'Vest%d'%seed,'Cloth',0)]; f.more_pixels('Vest%d'%seed,1.3)
    Q=[Vector(P[i]) for i in ring]; n=len(Q); Q=[(Q[i-1]+Q[i]*2+Q[(i+1)%n])/4 for i in range(n)]; mid=sum(Q,Vector())/n; rr_=[]
    for i in range(n+1):
        a=Q[i%n]; d=(Q[(i+1)%n]-Q[i-1]).normalized(); up=(Vector((0,0,1))-d*d.z).normalized(); side=d.cross(up); rr_.append([a+up*(.020+.052*math.cos(t))+side*.021*math.sin(t) for t in [2*math.pi*k/10 for k in range(10)]])
    cb=bmesh.new(); cv=[[cb.verts.new(p) for p in r] for r in rr_[:-1]]
    for i in range(n):
        for k in range(10): cb.faces.new((cv[i][k],cv[i][(k+1)%10],cv[(i+1)%n][(k+1)%10],cv[(i+1)%n][k]))
    O.append(f.finish(cb,'Neckband%d'%seed,'Cloth',0))
    f_=min((p for p in P if abs(p[0]-.30)<.06 and abs(p[2]-(S-.75))<.06),key=lambda p:p[1]); O.append(f.box('Tag','Tag',(.19,.41),(f_[1]-.022,f_[1]+.03),(S-.80,S-.70),.006))
    O.append(bar(f,'Hanger','Wood',[(-.58,0,S-.345),(-.16,0,S-.135),(0,0,S-.095),(.16,0,S-.135),(.58,0,S-.345)],.050,.07,4,12,.62))
    hook=bar(f,'Hook','Wire',[(0,0,S-.13),(0,0,H-.22),(0,.07,H-.14),(0,.066,H+.066),(0,-.066,H+.066),(0,-.066,H-.04)],.016,.05,5,10)
    for o in O: o.data.transform(Matrix.Translation((x,0,0))@Matrix.Rotation(math.radians((80,84,76)[seed-1]),4,'Z'))
    hook.data.transform(Matrix.Translation((x,0,0)))

vest(0, 1)
bar(f, 'Rail', 'Metal', [(-.8, 0, 0), (-.8, 0, H), (.8, 0, H), (.8, 0, 0)], .05)
f.save('--no-bake' not in sys.argv, uneven='cloth')
