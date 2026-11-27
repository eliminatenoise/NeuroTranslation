"""Named G4 tracking designs of the engineering part: (tracker class, tracker keyword arguments, reference keyword
arguments). Designs 'p0e_*' are the five part 0e controllers (g4_trials.DESIGNS, module settings of g4_track) run on the
contact-consistent references; the others are the controllers of g4c_control.py."""
import g4_track as gt


def _p0e(name):
    import g4_trials as gtr
    cls = gtr.apply(gtr.DESIGNS[name])
    if cls is gtr.ORIG_TRACKER:
        cls = gt.Tracker
    return cls


DESIGNS = {}


def get(name):
    if name.startswith('p0e_'):
        return _p0e(name[4:]), {}, {}
    import g4c_control as gc
    cls_name, kw, ref_kw = gc.DESIGNS[name]
    return getattr(gc, cls_name), dict(kw), dict(ref_kw)
