from programme import *
from PIL import Image
import subprocess as sp
p=sp.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s','768x144','-framerate','24','-i','-','-c:v','qtrle',work/'calendar.mov'],stdin=sp.PIPE)
empty=bytes(768*144*4)
pics={a:Image.open(stills/f'date{a}.png').convert('RGBA') for a,b,name in dates}
for f in range(2184):
    for a,b,txt in dates:
        if a*24<=f<b*24:
            opacity=min(1,(f-a*24)/10,(b*24-1-f)/10)
            im=pics[a].copy();im.putalpha(im.getchannel('A').point(lambda x:round(x*opacity)))
            p.stdin.write(im.tobytes());break
    else:p.stdin.write(empty)
p.stdin.close()
assert p.wait()==0
