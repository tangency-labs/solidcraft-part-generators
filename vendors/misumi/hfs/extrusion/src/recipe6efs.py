"""Re-emit the EFS6 sketches and tapping from the exact section loops.

Run with python3 -m src.recipe6efs from the generator folder (repository on PYTHONPATH).
No geometry is built here: this writes SolidCraft recipe commands only. It worked before the first
release and refuses the released recipe now (recipe8.py says why).
"""
import json
import math
from pathlib import Path
from .free import _arc_pt

from .recipe8 import emit_loop, refuse_released

def regenerate():
 G=Path(__file__).resolve().parents[1]
 from . import profiles as pr
 info={k:None for k,p in pr.P.items() if k.startswith("E")}
 # Regenerate sketches, thread faces and suppression rules from their boundaries.
 p=G/'parametric/hfs-other-shapes/hfs-other-shapes.recipe.json';cs=json.loads(p.read_text())['commands']
 refuse_released(cs)
 features=[];new=[];rules=[]
 C=lambda c,**p:dict(command=c,params=p)
 oldnames=set()
 for k in info:
  oldnames.update(['Profile'+k,'Extrusion'+k]);oldnames.update(c['params']['name'] for c in cs if c['command']=='solid.thread' and c['params']['name'].split('_')[0][4:]==k)
 # Remove geometry from sketch create through extrude, plus old thread commands.
 out=[];skip=False
 for c in cs:
  if c['command']=='sketch.create' and c['params']['name'] in oldnames:skip=True
  if skip:
   if c['command']=='solid.extrude':skip=False
   continue
  if c['command']=='solid.thread' and c['params']['name'] in oldnames:continue
  out.append(c)
 cs=[c for c in out if not (c["command"]=="config.row" and c["params"]["name"] in info)]
 # Each EFS section adds one configuration; existing geometry is untouched.
 import copy
 base=next(c for c in cs if c['command']=='config.row' and c['params']['name']=='3030')
 for no,k in enumerate(info,24):
  row=copy.deepcopy(base);row['params']['name']=k
  v=row['params']['values'];v['param:shape_no']=str(no);v['param:size']=k[1:];v['param:part_type']='EFS6'
  for key in list(v):
   if key.startswith('suppress:'):v[key]=True
  cs.append(row)
 for no,k in enumerate(info,24):
  sp=pr.P[k];fr=pr.free_of(sp);names=['Profile'+k,'Extrusion'+k];new.append(C('sketch.create',plane='YZ',name=names[0]));nl=na=0
  for lp in list(fr.loops.values()) + [[("A", (x,y), d/2, 0., 2*math.pi)] for x,y,d in sp.bores]:
   cmds,nl,na=emit_loop(lp,nl,na)
   new.extend(cmds)
  new.extend([C('sketch.finish'),C('solid.extrude',distance='length',name=names[1],body_name=names[1])])
  for side in 'LR':
   ti=0
   for bx,by,d in pr.tap_bores(sp):
    arcs=[s for lp in fr.loops.values() for s in lp if s[0]=='A' and math.dist(s[1],(bx,by))<.001 and abs(s[2]-d/2)<.001]
    # A full bore is one cylindrical face; all notched-bore arc faces are selected separately.
    points=[(bx+d/2,by)] if len(arcs)==2 and abs(sum(abs(s[4]) for s in arcs)-2*math.pi)<.001 else [_arc_pt(s,.5) for s in arcs]
    assert points,k
    for byp,bzp in points:
     ti+=1;name=f'Tap{side}{k}_{ti}';names.append(name);x=.5 if side=='L' else 3999.5
     new.append(C('solid.thread',faces=[dict(body=names[1],point=[x,byp,bzp])],single_face_selection=True,designation=sp.tap[0],extent='length',length=sp.tap[1],**{'from':[0 if side=='L' else 4000,byp,bzp]},name=name))
     cond=dict(type='all',conditions=[dict(type='parameter',parameter='tap_'+side.lower(),operator='eq',expression='1'),dict(type='parameter',parameter='shape_no',operator='eq',expression=str(no))])
     for on in (True,False):rules.append(dict(id=name+('-on' if on else '-off'),name=name+(' on' if on else ' off'),condition=cond if on else dict(type='not',condition=cond),effect=dict(type='drive_suppression',feature=name,value=not on)))
  rules.append(dict(id='fixed-lengths-'+k,name='K types of '+k+': 4000 mm only',condition=dict(type='all',conditions=[dict(type='parameter',parameter='fixed',operator='eq',expression='1'),dict(type='parameter',parameter='shape_no',operator='eq',expression=str(no))]),effect=dict(type='allow_parameter_values',parameter='length',expressions=['4000 mm']),enforce_on_edit=True))
   # Thread features are suppressed by default; rules enable the selected end.
  features+=names
 for c in cs:
  if c['command']=='config.configure':c['params']['features']=[n for n in c['params']['features'] if n not in oldnames]+features
  if c['command']=='config.row':
   v=c['params']['values']
   for n in oldnames:v.pop('suppress:'+n,None)
   v.update({'suppress:'+n:True for n in features})
   k=c['params']['name']
   if k in info:v.update({'suppress:Profile'+k:False,'suppress:Extrusion'+k:False})
  if c['command']=='config.rule':c['params']['rules']=[r for r in c['params']['rules'] if r['effect'].get('feature') not in oldnames and r['id'] not in {'fixed-lengths-'+k for k in info}]+rules
 idx=next(i for i,c in enumerate(cs) if c['command']=='config.configure');cs[idx:idx]=new;p.write_text('{"commands": [\n'+',\n'.join(json.dumps(c) for c in cs)+'\n]}\n')

if __name__ == "__main__":
    regenerate()
