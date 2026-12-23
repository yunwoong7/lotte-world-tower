from programme import *
from PIL import Image,ImageDraw,ImageFont,ImageFilter
fonts=Path('/System/Library/Fonts')
typeface='Avenir Next.ttc'
def text(x,y,s,font,size,index=0,tracking=0,color='#FCFBF8'):
    f=ImageFont.truetype(str(fonts/font),size,index=index)
    for c in s:
        d.text((x,y),c,font=f,fill=color,anchor='ls')
        x+=f.getlength(c)+tracking
def save(name):
    out=Image.new('RGBA',im.size)
    out.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(8)))
    out.alpha_composite(im)
    out.save(stills/name)
for start,end,stamp in dates:
    im=Image.new('RGBA',(768,144));d=ImageDraw.Draw(im)
    text(24,102,stamp,typeface,62,0,4)
    save(f'date{start}.png')
im=Image.new('RGBA',(1664,704));d=ImageDraw.Draw(im)
text(45,110,'2017. 04. 02',typeface,58,0,7,color='#FFE0B5')
text(33,348,'서울, 555미터','AppleSDGothicNeo.ttc',201,0,1)
text(44,466,'SEOUL, 555 METRES',typeface,62,0,11)
text(42,633,'2017. 04. 03   롯데월드타워 정식 개장','AppleSDGothicNeo.ttc',49,0,1,color='#EFD7BD')
save('end.png')
