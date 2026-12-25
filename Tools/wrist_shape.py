"""The girth of the first-person wrist: how much fuller the Thenar hand is made round the wrist joint, in bind centimetres.

The artist's hand is as long as a man's (19.3 cm on average, ours 17.8), but its wrist was 14.0 cm round where a man's is 17.6
(US Army survey of 2012). A hand of this length goes with about 16.3. Most of what was missing is depth, so the wrist looked
starved from the side. thenar_fit.py and arm_fit.py both use this, and SleeveCloth.h's table of cuts follows the same shape.
Everything from the middle of the palm to the finger tips stays where it was, so grips keep fitting. Bones and weights stay.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
AXIS=np.array((18.,32.,-40.))                    # the wrist joint; the forearm's line runs through it along Y
AT  =(-8. ,-7. ,-4. ,-1.5,0.   ,2.   ,4.  ,5.5)  # cm past the joint, the forearm negative
WIDE=(1.08,1.08,1.08,1.085,1.085,1.035,1.  ,1. )  # across the arm, thumb to little finger side
DEEP=(1.17,1.17,1.22,1.21,1.19,1.12,1.04,1. )    # palm to back
def grow(y):
    """How much wider and deeper the arm is at a distance past the joint."""
    t=np.clip(y,AT[0],AT[-1]);return PchipInterpolator(AT,WIDE)(t),PchipInterpolator(AT,DEEP)(t)
def fuller(points):
    """Either hand's points, made fuller round the wrist."""
    p=np.array(points,float);side=np.where(p[:,0]<0,-1.,1.);w,d=grow(p[:,1]-AXIS[1])
    p[:,0]=side*(AXIS[0]+(p[:,0]*side-AXIS[0])*w);p[:,2]=AXIS[2]+(p[:,2]-AXIS[2])*d
    return p
