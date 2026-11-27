from galeri import potret
from tokoh import PRESET
from stik import Cam
from PIL import Image, ImageChops, ImageDraw
import sys
names=[n for n in PRESET if n not in ('vi','matcha')]+[{'dasar':'noob','nama':'Custom'}]
poses=['lambai','tepuk','bicara_aktif','menari','tunjuk','pegang_hp']
count=0
for n in names:
 for h in ('depan','kiri','kanan'):
  for p in poses:
   a,b=[potret(n,160,200,Cam(0,-235,.36),ss=1,hadap=h,pose=p,t=t) for t in (0,.27)]
   assert ImageChops.difference(a.convert('RGB'),b.convert('RGB')).getbbox(),(n,h,p)
   count+=1
print(count,'motion pairs OK')
if len(sys.argv)>1:
 frames=[]
 for i in range(96):
  t=i/24; im=Image.new('RGB',(640,360),(235,240,246)); d=ImageDraw.Draw(im)
  for j,(n,h,p) in enumerate([('saka','kanan','lambai'),('key','depan','tepuk'),('noob','kiri','bicara_aktif'),('ibu','depan','menari')]):
   im.paste(potret(n,160,300,Cam(0,-235,.52),ss=1,hadap=h,pose=p,t=t),(j*160,30)); d.text((j*160+8,12),n+' / '+p,fill=(20,30,40))
  frames.append(im)
 frames[0].save(sys.argv[1],save_all=True,append_images=frames[1:],duration=42,loop=0)
