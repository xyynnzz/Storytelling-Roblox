from galeri import potret
from stik import Cam, font
from tokoh import PRESET
from PIL import Image, ImageDraw
import sys
names=[n for n in PRESET if n not in ('vi','matcha')]
assert len(names)==16
sheet=Image.new('RGB',(1200,4*320),(235,240,246)); d=ImageDraw.Draw(sheet)
count=0
for i,n in enumerate(names):
    x=i%4*300; y=i//4*320
    d.text((x+150,y+12),PRESET[n]['nama'],font=font('judul',20),fill=(20,30,40),anchor='mt')
    for j,h in enumerate(('depan','kiri','kanan')):
        im=potret(n,100,245,Cam(0,-235,.43),bg=(235,240,246),hadap=h,flip=-1 if h=='kiri' else 1,amp=.8,phase=.9)
        sheet.paste(im,(x+j*100,y+35)); d.text((x+j*100+50,y+290),h,font=font('judul',14),fill=(20,30,40),anchor='mm'); count+=1
for n in list(PRESET)+[{'dasar':'noob','nama':'Custom','rambut':'bob'}]:
    for h in ('kiri','kanan'):
        for phase,jump in [(0,0),(1.5,0),(2,1)]:
            potret(n,180,260,Cam(0,-235,.45),hadap=h,amp=1,phase=phase,jump_pose=jump); count+=1
if len(sys.argv)>1: sheet.save(sys.argv[1])
print(count,'renders OK')
