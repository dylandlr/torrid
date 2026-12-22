"""One ideal motion per invention. x runs from zero to the end of the illustrated movement."""
from math import pi, sin, cos, sqrt

def model(index, kind, a, b):
    input_value = lambda x: x
    units = ('turns', 'mm')
    if kind in ('gear', 'drum'):
        units = ('turns', 'turns')
        output = lambda x: x * a / b
        if kind == 'gear':
            mechanism = {0: 'Three gears', 33: 'Chain and sprockets'}.get(index, 'Two gears')
            desc = f'One turn of a wheel with {a:g} teeth drives a wheel with {b:g} teeth.'
        else:
            mechanism = 'Belt and pulleys'
            desc = f'The belt links a wheel {a*2:g} mm across to a second wheel {b*2:g} mm across.'
    elif kind == 'lever':
        mechanism = 'Lever'
        units = ('degrees', 'mm')
        input_value = lambda x: 60*x
        output = lambda x: b*sin(pi*x/3)
        desc = f'From the pivot to each end, the arms measure {a:g} and {b:g} mm. Start level.'
    elif kind == 'cam':
        mechanism = 'Cam and follower'
        units = ('degrees', 'mm')
        input_value = lambda x: 360*x
        output = lambda x: a*(1-cos(pi*min(1,min(x,1-x)*360/b)))/2
        desc = f'One full turn lifts the part {a:g} mm, holds it up and lowers it again.'
    elif kind == 'arm':
        mechanism = 'Hinged arm'
        units = ('degrees', 'mm')
        input_value = lambda x: 150*x
        output = lambda x: sqrt(a*a+b*b+2*a*b*cos(x*pi*5/6))
        desc = f'Two bars, {a:g} and {b:g} mm long. Reach is the gap between their free ends.'
    elif kind == 'rack':
        mechanism = 'Gear and toothed rail'
        output = lambda x: pi*a*b*x
        desc = f'The gear has {a:g} teeth. The circle where they drive the rail is {a*b:g} mm across.'
    elif kind == 'cross':
        mechanism = 'Scissor joint'
        units = ('mm', 'mm')
        input_value = lambda x: b*(1-x/2)
        output = lambda x: sqrt(a*a-input_value(x)**2)
        desc = f'Each crossed bar is {a:g} mm long. Move the pins closer together on each upright.'
    elif kind == 'crank':
        mechanism = 'Crank and sliding rod'
        units = ('degrees', 'mm')
        input_value = lambda x: 360*x
        output = lambda x: a*(1+cos(2*pi*x))+sqrt(b*b-a*a*sin(2*pi*x)**2)-b
        desc = f'The pin is {a:g} mm off centre. The {b:g} mm rod starts fully extended.'
    elif kind == 'fluid':
        mechanism = 'Hydraulic lift'
        units = ('mm', 'mm')
        input_value = lambda x: 12*x
        output = lambda x: input_value(x)*a/b
        desc = f'Liquid connects two pistons. Their flat ends measure {a:g} and {b:g} square centimetres.'
    else:
        assert kind == 'screw'
        mechanism = 'Sliding screw drive'
        input_value = lambda x: x*b
        output = lambda x: a * input_value(x)
        desc = f'Each turn of the screw shifts the slide {a:g} mm. The graph covers five turns.'
    return mechanism, desc, input_value, output, units
