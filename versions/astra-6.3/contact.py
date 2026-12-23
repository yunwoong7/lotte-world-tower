from programme import *
import io,subprocess as sp
from PIL import Image
src=film/'Jamsil - 1080p.mp4'
def grab(t,w):
    b=sp.check_output(['ffmpeg','-loglevel','error','-ss',str(t),'-i',src,'-frames:v','1','-vf',f'scale={w}:-2:flags=lanczos','-f','image2pipe','-vcodec','png','-'])
    return Image.open(io.BytesIO(b))
def sheet(ts,w,c,name):
    h=w*9//16
    canvas=Image.new('RGB',((w+4)*c-4,(h+4)*((len(ts)+c-1)//c)-4),'#121820')
    for i,t in enumerate(ts):canvas.paste(grab(t,w),((i%c)*(w+4),(i//c)*(h+4)))
    canvas.save(name,quality=95,subsampling=0)
sheet([7.25,17.45,26,34.4,39,46.3,56,68,72,75,82.8,89.62],576,3,film/'contact.jpg')
sheet([(a+b)/2 for a,b in zip(cuts,cuts[1:])],320,4,work/'all.jpg')
