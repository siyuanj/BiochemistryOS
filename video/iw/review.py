"""Compare the decoded standalone movie with the render and check activity around the snap."""
from pathlib import Path
import subprocess as sp
import sys
import numpy as np
from PIL import Image
import imageio_ffmpeg

root=Path(sys.argv[1])
ff=imageio_ffmpeg.get_ffmpeg_exe()
movie='school-delivery/Thanos-School.mp4'
beats=(0,44,117,174,224,286,338,347,359)
targets=(57,89,117,153,174,189,202,224,242,260,282,310,338,342,345)
sheets=[(16,35,47,59,86,112,147,173,190,205,217,228),(231,242,250,265,292,320,335,338,340,342,345,350)]
if sys.argv[2:]==['armor']:
    movie='armor-delivery/Thanos-Armor.mp4'
    beats=(0,36,90,146,185,230,266,275,287)
    targets=(48,70,90,126,144,158,168,185,199,216,226,246,266,270,273)
    sheets=[(13,28,39,47,68,87,120,145,157,170,180,188),(190,198,204,216,234,253,263,266,268,270,273,278)]
if sys.argv[2:]==['closeup']:
    movie='closeup-delivery/Thanos-Closeup.mp4'
    beats=(0,36,72,108,146,202,252,270,278,287)
    targets=(48,60,72,96,108,120,130,146,166,184,200,220,240,262,270,274)
    sheets=[(13,28,39,50,60,72,84,96,108,122,134,146),(166,184,200,216,234,252,260,266,270,273,277,281)]
cmd=[ff,'-v','error','-threads','4','-filter_threads','3','-i',movie]
raw=sp.check_output(cmd+['-vf','scale=192:108:flags=area,format=gray','-f','rawvideo','-'])
frames=np.frombuffer(raw,dtype=np.uint8).reshape(-1,108,192).astype(np.float32)
assert len(frames)==beats[-1]+1
delta=np.abs(np.diff(frames,axis=0)).mean(axis=(1,2))
print('mean change per section')
for lo,hi in zip(beats,beats[1:]):
    section=delta[lo:hi]
    print(lo,hi,'mean',round(section.mean(),3),'largest',lo+int(section.argmax())+1,round(section.max(),3))
start,stop=beats[1],beats[-2]
print('identical neighbors',np.nonzero(delta[start:stop]==0)[0]+start+1)
assert frames[start:stop+1].mean(axis=(1,2)).min()>12
for t in targets:
    path=root/'final'/f'{t:04d}.png'
    with Image.open(path) as im:
        gray=np.asarray(im.convert('L').resize((192,108),Image.Resampling.BOX)).astype(np.float32)
    errors=np.abs(frames[t-2:t+3]-gray).mean(axis=(1,2))
    print('match',t,'offset',int(errors.argmin())-2,'mean error',round(errors[2],3))
    assert errors[2]<10
for i,times in enumerate(sheets):
    selection='+'.join(f'eq(n\\,{v})' for v in times)
    sp.run(cmd+['-vf',f'select={selection},scale=416:234,tile=3x4','-frames:v','1','-q:v','2','-y',str(root/f'proof-{i}.jpg')],check=True)
print('VERIFIED')
