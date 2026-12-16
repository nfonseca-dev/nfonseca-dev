import sys
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
thr, k = int(sys.argv[1]), int(sys.argv[2])
im = Image.open('/home/nfonseca-dev/Imagens/85f89df2d69e4606299ceef5d7109c54.jpg').convert('L').resize((1198,830), Image.LANCZOS)
a = np.array(im.filter(ImageFilter.GaussianBlur(1)))
ink = a < thr
m = Image.fromarray((ink*255).astype('uint8')).filter(ImageFilter.MaxFilter(k))
fill = m.convert('RGB')
for seed in [(120,790),(1100,100),(560,450),(700,60),(560,700),(20,20)]:
    if fill.getpixel(seed)==(0,0,0): ImageDraw.floodfill(fill, seed, (255,0,0))
f = np.array(fill)
sea = (f[:,:,0]==255)&(f[:,:,1]==0)
land = Image.fromarray((~sea*255).astype('uint8')).filter(ImageFilter.MinFilter(k))
land.save('landmask.png')
out = np.zeros((830,1198,3),'uint8'); out[:]=(80,120,200); out[np.array(land)>0]=(240,230,200)
o = Image.fromarray(out); o = Image.blend(o, im.convert('RGB'), .35); o.save('seg.png')
