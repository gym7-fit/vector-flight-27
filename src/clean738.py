# Reste alter Schmutzstreifen aus der 737-Rumpftextur nehmen
import numpy as np
from PIL import Image
p='/home/claude/raw/air/b738_737800.webp';a=np.array(Image.open(p).convert('RGB')).astype(float);m=np.percentile(a.reshape(-1,3),60,axis=0);Image.fromarray((m+(a-m)*.2).clip(0,255).astype(np.uint8)).save(p,quality=90)
a=np.array(Image.open('/home/claude/raw/air/b738_det.webp').convert('RGB')).astype(float);a[...,1]=128+(a[...,1]-128)*.3
for k in('b738','b38m'):Image.fromarray(a.clip(0,255).astype(np.uint8)).save(f'/home/claude/raw/air/{k}_det.webp',quality=92)
