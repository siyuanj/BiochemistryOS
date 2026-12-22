"""Check delivery timings, decode all frames, verify a credit QR, and print audio levels."""
import json
from pathlib import Path
import subprocess as sp
import sys

import numpy as np
from PIL import Image
import zxingcpp

root,ff,width=sys.argv[1:]
root=Path(root)
width=int(width)
inspect=root/'inspect'
expected={'Thanos-Snap':330,'BiochemistryOS-Finale':504,'BiochemistryOS-Thanos':2088}
school=(root/'Thanos-School.mp4').exists()
closeup=(root/'Thanos-Closeup.mp4').exists()
armor=closeup or (root/'Thanos-Armor.mp4').exists()
cut='Closeup' if closeup else 'Armor'
if school:
    expected={'Thanos-School':360,'BiochemistryOS-School-Finale':504,'BiochemistryOS-School':2088}
if armor:
    expected={f'Thanos-{cut}':288,f'BiochemistryOS-{cut}-Finale':432,f'BiochemistryOS-{cut}':2016}
for name,frames in expected.items():
    f=str(root/(name+'.mp4'))
    streams=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',f]))['streams']
    v,a=streams
    assert (v['codec_name'],v['width'],v['height'],v['r_frame_rate'],v['pix_fmt'])==('h264',width,width*9//16,'30/1','yuv420p'), v
    assert int(v['nb_frames'])==frames, (name,v['nb_frames'])
    assert (a['codec_name'],a['channels'])==('aac',2)
    assert all(abs(float(s['duration'])-frames/30)<.034 and abs(float(s['start_time']))<.01 for s in [v,a])
    args=[ff,'-nostdin','-v','error','-xerror','-threads','4','-filter_threads','2','-i',f]
    sp.run(args+['-map','0:v','-f','null','-'],check=True)
    samples=np.frombuffer(sp.check_output(args+['-vn','-ac','1','-ar','44100','-f','f32le','-']),dtype='<f4')
    peak=np.abs(samples).max()
    print(name,frames,'audio peak',float(peak))
    assert .01<peak<1.05
    if name.startswith('Thanos-'):
        onset=(270 if armor else 342 if school else 342-44)*1470
        window=samples[onset-2205:onset+2205]
        drift=(np.abs(window).argmax()-2205)/44.1
        print('attack relative to snap (ms)',round(drift,3))
        if armor:
            assert abs(drift)<16.67
        continue
    qr=inspect/(name+'-qr.png')
    sp.run(args+['-ss',str((frames-46)/30),'-frames:v','1','-y',str(qr)],check=True)
    barcode=zxingcpp.read_barcode(Image.open(qr))
    print('QR',barcode.text if barcode else 'unreadable')
    if width>=1280:
        assert barcode and barcode.text=='https://siyuanj.github.io/BiochemistryOS/'

# A small contact sheet is enough to inspect edits without copying the source frames.
movie='BiochemistryOS-School-Finale.mp4' if school else 'BiochemistryOS-Finale.mp4'
edit=[0,25,44,50,57,104,172,224,244,270,292,320,338,342,346,359,368,420]
snap=[310,328,333,336,338,339,340,341,342,343,346,349]
if armor:
    movie=f'BiochemistryOS-{cut}-Finale.mp4'
    edit=[0,21,36,41,47,81,144,185,201,216,235,250,266,270,274,287,296,348]
    snap=[246,256,261,264,266,267,268,269,270,271,274,277]
for prefix,times in [('edit',edit),('snap',snap)]:
    select='+'.join('eq(n\\,'+str(t)+')' for t in times)
    sp.run([ff,'-nostdin','-v','error','-threads','4','-filter_threads','2','-i',str(root/movie),
            '-vf',f'select={select},scale=384:216,tile=3x{len(times)//3}', '-frames:v','1','-q:v','2','-y',str(inspect/(prefix+'.jpg'))],check=True)
print('CHECKED',root)
