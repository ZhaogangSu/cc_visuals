"""电影机成像：高光红晕、柔光、暗角、边缘微虚、颗粒、调色。全片统一。只靠 ffmpeg。
    python3 look_post.py 入 出            入可以是图或视频；出片脚本直接 import CHAIN（放在字幕之前）
"""
import subprocess,sys
# 注意：ffmpeg 的 blend=normal，all_opacity 是第一路输入的比例。柔光必须放第一路，不然整张糊掉。
def chain(h=540,grain=1.0):
    r=h/1080
    return (f"format=gbrp10le,split=3[a][b][c];"
     f"[b]curves=all='0/0 0.62/0 0.86/0.5 1/1',gblur=sigma={26*r:.2f},colorchannelmixer=rr=1:gg=.34:bb=.12[hal];"
     f"[c]gblur=sigma={9*r:.2f}[soft];"
     f"[soft][a]blend=all_mode=normal:all_opacity=.07[s];[s][hal]blend=all_mode=screen:all_opacity=.30,"
     f"curves=r='0/0.012 0.22/0.185 0.5/0.505 0.8/0.835 1/0.985':g='0/0.014 0.22/0.19 0.5/0.5 0.8/0.82 1/0.975':b='0/0.026 0.22/0.205 0.5/0.49 0.8/0.785 1/0.94',"
     f"eq=saturation=.92,vignette=angle=PI/9,format=yuv444p10le,noise=c0s={6*grain:.1f}:c0f=t+u:c1s={2*grain:.1f}:c1f=t+u:c2s={2*grain:.1f}:c2f=t+u")
CHAIN=chain()
if __name__=='__main__':
    h=int(subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=height','-of','csv=p=0',sys.argv[1]],capture_output=True,text=True).stdout.split()[0].strip(','))
    subprocess.run(['ffmpeg','-v','error','-y','-i',sys.argv[1],'-filter_complex','[0:v]'+chain(h),*(['-frames:v','1','-q:v','2','-pix_fmt','yuvj444p'] if sys.argv[2].endswith('.jpg') else ['-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-c:a','copy']),sys.argv[2]],check=True)
