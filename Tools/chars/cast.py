"""Who is walking around Willow River. Geometry recipes only; looks are painted later."""
from sculpt import *
def make(name, base=None):
    b = base or load()
    if name == 'Clerk':  s = Sculpt(b, True, 0, 1.0, 11, .3); s.mouth(.9, .4); s.openjaw(9); s.wound((-.033, -.098, 1.652), (.016, .03, .012), .004, hole=True); s.wound((.055, -.02, 1.56), (.030, .03, .028), .010)
    elif name == 'Worker': s = Sculpt(b, True, 0, 1.25, 23, .6); s.mouth(1.0); s.openjaw(14); s.wound((.050, -.075, 1.715), (.022, .03, .020), .007); s.wound((-.06, -.06, 1.40), (.05, .05, .05), .014)
    elif name == 'Auntie': s = Sculpt(b, False, .35, .85, 37, .9); s.mouth(.7, -.5); s.openjaw(8); s.wound((.040, -.085, 1.665), (.020, .03, .015), .006); s.wound((-.05, -.03, 1.55), (.03, .04, .03), .010)
    elif name == 'Nurse': s = Sculpt(b, False, 0, 1.15, 41, .2); s.mouth(1.0, .3); s.openjaw(12); s.wound((0, -.075, 1.565), (.034, .03, .024), .012); s.wound((-.045, -.085, 1.690), (.013, .03, .017), .005)
    elif name == 'Bare': s = Sculpt(b, True, -.5, 1.4, 53, .5); s.mouth(1.1); s.openjaw(17); s.wound((.0, -.115, 1.695), (.010, .02, .011), .006); s.wound((.09, -.10, 1.24), (.06, .06, .075), .020); s.wound((-.10, -.08, 1.42), (.05, .05, .04), .010)
    elif name == 'Father': s = Sculpt(b, True, 0, .85, 67, .45); s.mouth(.5); s.openjaw(5); s.wound((.052, -.02, 1.565), (.028, .03, .030), .009)
    elif name == 'Butcher': s = Sculpt(b, True, 1.15, .55, 79, .5); s.mouth(.8); s.openjaw(10); s.wound((-.046, -.085, 1.675), (.020, .03, .022), .007)
    elif name == 'Girl': s = Sculpt(b, False, -.1, 1.1, 83, .1); s.mouth(1.0, -.3); s.openjaw(15); s.wound((.030, -.098, 1.650), (.015, .03, .011), .004, hole=True)
    elif name == 'Xiaoman': s = Sculpt(b, False, 0, 0., 91, 0., kid=True)
    elif name == 'Soldier': s = Sculpt(b, True, .1, 0., 97, .1)
    elif name == 'Hero': s = Sculpt(b, True, .12, .12, 101, .3)
    else: raise KeyError(name)
    s.name = name; return s
NAMES = ['Clerk', 'Worker', 'Auntie', 'Nurse', 'Bare', 'Father', 'Butcher', 'Girl']
