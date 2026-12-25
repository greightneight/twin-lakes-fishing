from PIL import Image
import os
im=Image.new('RGB',(5800,5800));n=0
for i in range(4):
    for j in range(4):
        v=f'look/air/v{i}{j}.png'
        try:p=Image.open(v).convert('RGB').resize((1450,1450),Image.LANCZOS);n+=1
        except Exception:
            p=Image.open(f'look/air/t{i}{j}.png').convert('RGB');h=1450*(.725/1.0640);p=p.resize((1450,1450),Image.LANCZOS,box=(0,725-h/2,1450,725+h/2))
        im.paste(p,(i*1450,j*1450))
im.save('look/air/twins.png');print('sharp tiles',n)
