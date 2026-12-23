from programme import *
import subprocess as sp
for year,fy in [(2011,.38),(2015,.12)]:
    frames=lengths[year]*24
    # Actual site photographs, held at native aspect. A slow optical push on the first two.
    drift=.046
    vf=f"scale=3840:2160:force_original_aspect_ratio=increase:flags=lanczos:in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setsar=1,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709,crop=3840:2160:(iw-3840)*.5:(ih-2160)*{fy},setsar=1"
    if drift:vf+=f",scale=5760:3240,zoompan=z='1+on*{drift}/{frames}':x='iw*(1-1/zoom)/2':y='ih*(1-1/zoom)/2':d={frames}:s=3840x2160:fps=24"
    sp.run(['ffmpeg','-nostdin','-loglevel','error','-y','-threads','1','-filter_threads','1','-loop','0','-framerate','24','-i',stills/f'{year}.jpg','-vf',vf,'-frames:v',str(frames),'-c:v','libx264','-preset','fast','-crf','12','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-video_track_timescale','12288',work/f'{year}.mp4'],check=True)
