"""On-screen graphics for the vertical episode, composited after the photo inserts."""
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ep01_timeline import END_CARD_START, END_INVITE_START, OPENING_FRAMES, OPENING_FADE

GRAPHITE = (16, 24, 32)
PAPER = (255, 244, 232)
LIME = (214, 244, 142)
AMBER = (255, 206, 141)
HUD_POS = (66, 144)


@cache
def typeface(size):
    for path in (
        Path("C:/Windows/Fonts/bahnschrift.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ):
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


def angular_box(draw, width, height, cut, fill, offset=(0, 0)):
    x, y = offset
    draw.polygon(((x+cut,y),(x+width,y),(x+width,y+height-cut),
                  (x+width-cut,y+height),(x,y+height),(x,y+cut)),fill=fill)


@cache
def opening_title(episode="01", name="Не включать"):
    width,height=850,430
    layer=Image.new("RGBA",(width,height))
    draw=ImageDraw.Draw(layer)
    angular_box(draw,244,54,10,LIME,offset=(2,4))
    draw.text((124,31),f"СЕРИЯ {episode}",font=typeface(35),fill=GRAPHITE,anchor="mm")
    draw.text((2,108),"ЭХО",font=typeface(175),fill=PAPER,anchor="lt",
              stroke_width=2,stroke_fill=(*GRAPHITE,202))
    draw.text((5,270),"СПАЛЬНЫХ РАЙОНОВ",font=typeface(65),fill=PAPER,anchor="lt",
              stroke_width=1,stroke_fill=(*GRAPHITE,185))
    draw.line(((5,364),(63,364)),fill=LIME,width=5)
    draw.text((80,363),f"«{name}»",font=typeface(38),fill=PAPER,anchor="lm")
    return layer


@cache
def opening_shade():
    # Keep the lamp and cassette lit, while the lettering sits over the cooler left side.
    tile=Image.new("RGBA",(54,96),GRAPHITE)
    alpha=Image.new("L",tile.size)
    alpha.putdata([round(109*max(0,1-abs(y-19)/25)*max(0,1-x/54)**.63)
                   for y in range(96) for x in range(54)])
    tile.putalpha(alpha)
    return tile.resize((1080,1920),Image.Resampling.BICUBIC)


def composite_opening(canvas, frame, episode="01", name="Не включать"):
    remaining=OPENING_FRAMES-5-frame
    opacity=min(1.,remaining/OPENING_FADE)
    if opacity<=0:
        return
    shade=opening_shade()
    title=opening_title(episode,name)
    if opacity<1:
        shade=shade.copy()
        title=title.copy()
        for layer in (shade,title):
            layer.putalpha(layer.getchannel("A").point(lambda value:round(value*opacity)))
    canvas.alpha_composite(shade)
    approach=(1-min(1,frame/10))**3
    canvas.alpha_composite(title,(78-round(approach*15),230+round(approach*9)))


@cache
def hud(mode, active):
    color = LIME if mode == "ЗАПИСЬ" else AMBER
    layer=Image.new("RGBA",(312,66))
    draw=ImageDraw.Draw(layer)
    angular_box(draw,303,57,13,(*GRAPHITE,90),offset=(8,8))
    angular_box(draw,303,57,13,(*GRAPHITE,240))
    draw.rounded_rectangle((13,9,142,48),radius=6,fill=color)
    draw.text((78,29),"2026" if mode=="ЗАПИСЬ" else "1999",
              font=typeface(28),fill=GRAPHITE,anchor="mm")
    if mode == "ЗАПИСЬ":
        draw.ellipse((157,23,168,34),fill=(*color,255 if active else 96))
    elif mode == "ПЕРЕМОТКА":
        for x in (154,163):
            draw.polygon(((x+6,21),(x+6,36),(x,28)),fill=color)
    else:
        draw.polygon(((157,20),(157,36),(169,28)),fill=color)
    draw.text((180,29),mode,font=typeface(18),fill=PAPER,anchor="lm")
    return layer


@cache
def ending():
    width,height=615,158
    layer=Image.new("RGBA",(width+16,height+17))
    draw=ImageDraw.Draw(layer)
    angular_box(draw,width,height,25,(*GRAPHITE,115),offset=(13,13))
    angular_box(draw,width,height,25,(*GRAPHITE,248))
    draw.rectangle((0,44,5,115),fill=AMBER)
    draw.rounded_rectangle((30,23,258,58),radius=5,fill=AMBER)
    draw.text((144,40),"ЭХО СПАЛЬНЫХ РАЙОНОВ",font=typeface(15),fill=GRAPHITE,anchor="mm")
    draw.text((30,83),"Продолжение следует",font=typeface(41),fill=PAPER,anchor="lm")
    draw.line(((549,87),(589,87),(575,73)),fill=AMBER,width=4,joint="curve")
    draw.line(((589,87),(575,101)),fill=AMBER,width=4)
    return layer


@cache
def end_invite():
    layer=Image.new("RGBA",(575,38))
    ImageDraw.Draw(layer).text((0,19),"Подпишись, чтобы не пропустить продолжение",
                               font=typeface(24),fill=(*PAPER,218),anchor="lm")
    return layer


def slide_in(layer, frame, start):
    t = min(1,(frame-start)/13)
    ease = 1-(1-t)**3
    if t < 1:
        layer=layer.copy()
        layer.putalpha(layer.getchannel("A").point(lambda value:round(value*ease)))
    return layer, ease


def composite_graphics(canvas, frame):
    if frame < OPENING_FRAMES-1:
        composite_opening(canvas,frame)
        return
    mode = "ЗАПИСЬ" if frame < 330 else "ПЕРЕМОТКА" if frame < 480 else "АРХИВ"
    # The fretboard close-up puts Vovan's forehead in the usual HUD position.
    hud_pos=(702,HUD_POS[1]) if 1240<=frame<1325 else HUD_POS
    canvas.alpha_composite(hud(mode, mode=="ЗАПИСЬ" and frame%30<22),hud_pos)
    if frame >= END_CARD_START:
        card, ease = slide_in(ending(),frame,END_CARD_START)
        canvas.alpha_composite(card,(65,round(1550+(1-ease)*48)))
    if frame >= END_INVITE_START:
        invite, ease = slide_in(end_invite(),frame,END_INVITE_START)
        canvas.alpha_composite(invite,(95+round((1-ease)*26),1662))
