import json,os,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parents[1];ROOT=P; NET=P/'runs/orbassano.net.xml';DETS=P/'network/detectors.add.xml'
ROUTES=json.loads((P/'network/local_routes.json').read_text()); SUMO=os.environ.get('SUMO_EXE','sumo')
S=['40095','40097','40098']

def schedule(x,folder,seed):
 rng=np.random.default_rng(seed);rt=ET.Element('routes');ET.SubElement(rt,'vType',id='car',vClass='passenger',speedDev='0.1')
 for j,rs in enumerate(ROUTES):
  for k,r in enumerate(rs):ET.SubElement(rt,'route',id=f'r{j}_{k}',edges=' '.join(r['edges']))
 schedule=[]
 for t,nums in enumerate(np.vstack([x[:3],x])):
  for j,nn in enumerate(np.maximum(0,np.rint(nums).astype(int))):
   rs=ROUTES[j];prob=np.array([1/(1+3*r['turns']) for r in rs],float);prob/=prob.sum()
   for k in range(nn):
    rid=int(rng.choice(len(rs),p=prob));lane=rs[rid]['start_lanes'][k%len(rs[rid]['start_lanes'])]
    tm=t*300+(k+rng.uniform(.1,.9))*300/nn;schedule.append((tm,j,rid,lane))
 schedule.sort()
 for i,(tm,j,rid,lane) in enumerate(schedule):ET.SubElement(rt,'vehicle',id=f'v{i}',type='car',route=f'r{j}_{rid}',depart=f'{tm:.3f}',departLane=str(lane),departSpeed='max')
 ET.ElementTree(rt).write(folder/'demand.rou.xml',encoding='utf-8',xml_declaration=True);return len(schedule)

def run(x,label,seed,keep=False):
 folder=P/'runs'/label;folder.mkdir(parents=True,exist_ok=True);n=schedule(x,folder,seed)
 # Detector output paths are relative to the additional file.
 ET.parse(DETS).write(folder/'detectors.add.xml',encoding='utf-8',xml_declaration=True)
 cmd=[SUMO,'-n',str(NET),'-r',str(folder/'demand.rou.xml'),'-a',str(folder/'detectors.add.xml'),'--begin','0','--end','4800','--seed',str(seed),'--time-to-teleport','-1','--no-step-log','true','--summary-output',str(folder/'summary.xml'),'--duration-log.statistics','true']
 with (folder/'run.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
 y=np.zeros((12,3));extra=np.zeros(12)
 for e in ET.parse(folder/'e1.xml').getroot().iter('interval'):
  t=float(e.get('begin'));sid,lane=e.get('id').split('_')
  if 900<=t<4500:
   i=int((t-900)//300);q=int(e.get('nVehContrib'))
   if sid=='40095' and lane=='0':extra[i]+=q
   else:y[i,S.index(sid)]+=q
 last=list(ET.parse(folder/'summary.xml').getroot().iter('step'))[-1];h={k:int(last.get(k)) for k in ['inserted','waiting','running','arrived','collisions','teleports','discarded']};h['scheduled']=n
 if not keep:
  for f in folder.iterdir():f.unlink()
  folder.rmdir()
 return y,h,extra

