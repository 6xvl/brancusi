"""python paint.py OUT      two tiling carpet pictures: the fan field (6 x 6 studs) and the border strip (1.5 across, 10 along).

The rolled edge, the raised pile and the shinier thread are in the normal and roughness maps, none of it in the mesh.
"""
import os, sys
import numpy as np
from PIL import Image
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True)
rng=np.random.default_rng(7)
hexc=lambda h:np.array([int(h[i:i+2],16) for i in(0,2,4)],float)
RED,DEEP,INK,GOLD,CREAM,ROSE=map(hexc,("7d1a22","5c1119","1d2029","b08a4c","d9ccb0","94302f"))
SS=3
def paint(name,w,h,wide,tall,pattern,shape=None):
    X,Y=np.meshgrid((np.arange(w*SS)+.5)/(w*SS)*wide,(np.arange(h*SS)+.5)/(h*SS)*tall)
    # layers: colour, pile height, roughness. Averaging the oversampled picture gives smooth edges.
    L=np.dstack([np.tile(RED,(h*SS,w*SS,1)),np.full(X.shape,.5),np.full(X.shape,.93)])
    def put(m,c,height,rough): L[m]=[*c,height,rough]
    pattern(X,Y,put)
    L=L.reshape(h,SS,w,SS,5).mean((1,3)); col,pile,rough=L[...,:3],L[...,3],L[...,4]
    kx,ky=round(wide*32),round(tall*32)                                   # 32 knots a stud, whole knots per tile
    px,py=(np.arange(w)+.5)/w*kx,(np.arange(h)+.5)/h*ky; ix,iy=px.astype(int),py.astype(int)
    FX,FY=np.meshgrid(px-ix-.5,py-iy-.5); tuft=np.clip(1-(np.abs(FX)*1.75)**2.6*.55-(np.abs(FY)*1.85)**2.6*.8,0,1)
    fuzz=rng.normal(0,1,(h,w)); fuzz=(fuzz+np.roll(fuzz,1,0)+np.roll(fuzz,2,0))/3
    lum=(1+rng.normal(0,.04,(ky,kx)))[iy][:,ix]
    form=np.zeros((h,w)); shade=np.ones((h,w))
    if shape: form,shade=shape((np.arange(w)+.5)/w*wide); form,shade=np.tile(form,(h,1)),np.tile(shade,(h,1))
    soft=sum(np.roll(pile,(a,b),(0,1)) for a in(-1,0,1) for b in(-1,0,1))/9
    out=np.clip(col*(lum*(.76+.28*tuft+.05*fuzz)*shade*(.88+.24*soft))[...,None],0,255)
    H=tuft*.8+fuzz*.1+soft*4+form
    d=lambda a,ax:np.roll(a,-1,ax)-np.roll(a,1,ax)
    dx,dy=d(H,1),d(H,0)
    if shape: dx[:,[0,-1]]=dx[:,[1,-2]]                                    # the strip repeats along, not across
    n=np.dstack([-dx*.55,dy*.55,np.ones_like(dx)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    R=np.clip(rough-.05*tuft+.02*fuzz,0,1)*255
    for k,a in(("color",out),("normal",(n*.5+.5)*255),("rough",R)): Image.fromarray(a.astype(np.uint8)).save(os.path.join(OUT,f"{name}_{k}.png"))
def field(X,Y,put):
    W,R=3.0,1.5                                                            # a fan is 3 wide so doors 12 apart each sit on a fan
    row=np.floor(Y/R); dy=Y-row*R; cx=X/W-(row%2)*.5; dx=(cx-np.round(cx))*W
    d=np.hypot(dx,dy); a=np.arctan2(dx,dy); fan=d<R
    put(fan,DEEP,.35,.95)
    put(fan&(np.abs((a/(np.pi/8)+.5)%1-.5)*np.pi/8*d<.04)&(d>.5)&(d<R-.25),ROSE,.6,.9)
    put(fan&(d>R-.15)&(d<R-.05),GOLD,1,.58)
    put(fan&(d<.42),RED,.55,.93); put(fan&(d<.24),GOLD,1,.58)
def border(X,Y,put):
    P=1.25; v=np.abs(Y/P-np.round(Y/P))*P; u=np.abs(X-.68); q=u+v         # a true diamond, so it folds cleanly round a corner
    put(X<9,INK,.35,.95); put(X<.1,GOLD,1,.58)
    put(u<.035,GOLD,1,.58)
    for r,c,h,g in((.47,GOLD,1,.58),(.38,INK,.35,.95),(.26,RED,.6,.93),(.11,CREAM,.9,.8)): put(q<r,c,h,g)
    put((X>1.2)&(X<1.28),CREAM,.9,.8); put(X>=1.28,DEEP,.5,.9)
def hem(x):
    t=np.clip((x-1.28)/.22,0,1); roll=np.sqrt(np.clip(1-(2*t-1)**2,0,1))   # bound edge: rounds up, then down to the floor
    return np.where(x>1.28,roll*9,0),np.where(x>1.28,.62+.38*roll**.6,1)
if __name__ == "__main__":
    paint("field", 1024, 1024, 6, 6, field)
    paint("border", 256, 2048, 1.5, 10, border, hem)
