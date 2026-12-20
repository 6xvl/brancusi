"""staff door with its frame. x = along the wall (hinge left), -y = the room it opens into, y 0 = middle of the leaf"""
import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tools')); from loops import *
f=Forge('staff',sys.argv[sys.argv.index('--')+1]); W=2.13
hole=rr(-.75,.75,4.62,7.08,.14)
slab(f,'Leaf','Leaf',rr(-W,W,.05,8.835,.02),hole,(-.14,.14),.018); f.more_pixels('Leaf',1.15)
for s,n in ((-1,'Front'),(1,'Back')):
    run(f,'Bead'+n,'Metal',hole,[(o,y*-s) for o,y in ((.17,-.135),(.17,-.165),(.14,-.19),(.02,-.19),(-.035,-.165),(-.075,-.10),(-.075,-.035),(.01,-.035),(.01,-.135))],True,.006)
    way='-y' if s<0 else 'y'
    turned(f,'Rose','Metal',(1.70,s*.14,4.31),[(.29,-.02),(.29,.02),(.27,.045),(.20,.058),(.12,.066),(.105,.10),(.10,.17),(.125,.205),(.19,.235),(.235,.275),(.25,.325),(.24,.375),(.20,.41),(.13,.43),(.065,.435),(.06,.428),(0,.428)],way)
    turned(f,'Lock','Metal',(1.70,s*.14,3.62),[(.15,-.02),(.15,.015),(.135,.035),(.085,.042),(.08,.06),(.07,.066),(0,.066)],way,32)
    f.box('Slot','Dark',(1.685,1.715),tuple(sorted((s*.200,s*.2085))),(3.58,3.66),.003)
    slab(f,'Kick','Metal',rr(-1.98,1.98,.14,1.04,.05),None,tuple(sorted((s*.135,s*.162))),.006)
    for x in (-1.88,-.63,.63,1.88):
        for z in (.24,.94): screw(f,'Metal',(x,s*.16,z),way)
f.box('Edge plate','Metal',(W-.01,W+.008),(-.07,.07),(3.95,4.67),.004); f.box('Latch','Metal',(W-.02,W+.055),(-.045,.045),(4.23,4.39),.012)
# three butt hinges: the pin stands proud of the room's face, which is the line the door turns on
for z in (1.05,4.45,7.85):
    f.box('Hinge leaf','Metal',(-2.185,-1.90),(-.165,-.13),(z-.31,z+.31),.006)
    for i in range(5): f.cyl('Knuckle'+'AB'[i%2],'Metal' if i%2 else 'FrameMetal',(-2.185,-.20),.058,(z-.31+i*.124+.004,z-.31+(i+1)*.124-.004),'z',14,.006)
    for s in (-1,1): f.cyl('Pin cap','Metal',(-2.185,-.20),.045,tuple(sorted((z+s*.30,z+s*.345))),'z',16,.012)
    for d in (-.2,0,.2): screw(f,'Metal',(-1.99,-.163,z+d),r=.028)
slab(f,'Pane','Glass',rr(-.72,.72,4.65,7.05,.12),None,(-.045,.045),0)
# frame: one length of folded steel up, over and down, with the stop the door closes against
o=2.165; path=[(o,-.02),(o,8.87),(-o,8.87),(-o,-.02)]
run(f,'Frame','Frame',path,[(0,-.345),(.02,-.365),(.31,-.365),(.33,-.345),(.33,-.20),(.10,-.20),(.10,1.18),(0,1.18),(0,.34),(-.13,.34),(-.13,.175),(0,.175)],False,.012)
run(f,'Seal','Seal',path,[(-.115,.18),(-.105,.145),(-.06,.128),(-.015,.145),(-.005,.18)],False,0)
for z in (1.05,4.45,7.85): f.box('Frame hinge','FrameMetal',(-2.44,-2.185),(-.385,-.35),(z-.31,z+.31),.006); [screw(f,'FrameMetal',(-2.34,-.383,z+d),r=.028) for d in (-.2,0,.2)]; f.box('Knuckle web','FrameMetal',(-2.235,-2.150),(-.375,-.19),(z-.302,z-.194),.006); f.box('Knuckle web','FrameMetal',(-2.235,-2.150),(-.375,-.19),(z+.194,z+.302),.006)
f.box('Strike','FrameMetal',(2.155,2.17),(-.09,.09),(3.95,4.67),.003)
f.save(uneven='made before the hand-laid sheet: copy its shapes, not its texture')
