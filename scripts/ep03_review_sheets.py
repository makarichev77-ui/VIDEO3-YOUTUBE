"""Lay out the rendered camera tests and the four costume views for handoff."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parents[1]
src=root/"out/ep03_base"
out=root/"assets/previews/ep03_base"
out.mkdir(exist_ok=True,parents=True)
try:
    font=ImageFont.truetype("arial.ttf",17)
except OSError:
    font=ImageFont.truetype("DejaVuSans.ttf",17)


def contact(name,paths,labels,cols,width,height):
    rows=(len(paths)+cols-1)//cols
    sheet=Image.new("RGB",(cols*width,rows*(height+27)),"#242b32")
    draw=ImageDraw.Draw(sheet)
    for i,(path,label) in enumerate(zip(paths,labels,strict=True)):
        with Image.open(path) as image:
            image.thumbnail((width,height),Image.Resampling.LANCZOS)
            x=i%cols*width
            y=i//cols*(height+27)
            sheet.paste(image,(x+(width-image.width)//2,y))
        draw.text((x+5,y+height+2),label,font=font,fill="#f3dfbf")
    sheet.save(out/name,quality=92)


names=["Санька","Димон","Вован","Натька","Тётя Зина","Покупатель","Почтальон","Дворник"]
angles=["анфас","+90°","спина","−90°"]
contact("cast.jpg",sorted((src/"turns").glob("actor*.png")),
        [f"{n} · {a}" for n in names for a in angles],4,180,212)
shots=sorted((src/"shots").glob("*.jpg"))
contact("boards.jpg",shots,[f"План {p.stem}" for p in shots],5,168,299)
