import sys,importlib
sys.path.insert(0,r'G:\创作\凌晨三点\电影\03_资产系统\制作工程\角色与动作完善_20261025\tools')
import cast_build,cast_motion
importlib.reload(cast_build);importlib.reload(cast_motion)
rig,body=cast_build.build('ZJS')
cast_motion.build('ZJS',rig,body)
