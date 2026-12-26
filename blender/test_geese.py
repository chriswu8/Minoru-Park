"""five minutes of goose life with the Blender walking code"""
import bpy,sys,os,math,collections,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import walk_in_blender as W
from mathutils import Vector
w=W.Walker(); F=w.flock; seen=collections.Counter(); bad=set(); T=time.time(); go=collections.Counter()
# far-off birds rest, so visit each flock in turn
for k in {id(b['f']):b for b in F.birds}.values():
    p=Vector((k['x']+25,k['y'],0))
    for i in range(1800):
        F.step(.05,p)
        for n,b in enumerate(F.birds):
            if b['f'] is not k['f']: continue
            seen[b['act']]+=1; go[n]+=b['v']*.05
            if i%20==0:
                if w.lake(Vector((b['x'],b['y'],0)))!=bool(b['f']['water']): bad.add((n,'wrong side of the shore'))
                for m,o in enumerate(F.birds[:n]):
                    if math.dist((b['x'],b['y']),(o['x'],o['y']))<.35: bad.add((n,m,'overlap'))
b=F.birds[0]; p=Vector((b['x']+1.2,b['y'],0)); [F.step(.05,p) for _ in range(100)]
if math.dist((b['x'],b['y']),p[:2])<2: bad.add('does not give way')
for a in F.LOOP:
    if not seen[a]: bad.add('never '+a)
if min(go[n] for n in range(len(F.birds)))<1: bad.add('one hardly moves')
print('note',dict(seen),round((time.time()-T)*1e6/1800/9),'us a step'); [print('FAIL',b) for b in bad]; print('RESULT blender geese:','FAIL' if bad else 'PASS')
# walk along the ditch and lakeside in all directions: never thrown back
import random; R=random.Random(4); back=0; km=0; T=time.time()
while time.time()-T<45:
    x,y=R.uniform(-150,110),R.uniform(90,380); w.p=Vector((x,y,1.)); w.settle(); w.v*=0
    if w.p.z<-1 or w.p.z>1.5 or w.lake(w.p): continue
    a=R.uniform(0,6.283); d=Vector((math.cos(a),math.sin(a),0)); v=R.choice((W.WALK,W.RUN))
    for i in range(int(40/v/.05)):
        o=w.p.copy(); w.push(d*v,False,.05); m=(w.p-o); km+=m.length/1000
        if m.xy.length>v*.05*1.5+.3: back+=1; print('FAIL thrown back',o,w.p); break
print(f'RESULT blender roam: {km:.1f} km','PASS' if not back else f'FAIL {back}')
