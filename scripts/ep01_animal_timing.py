"""Motion cues shared by the courtyard animation and Foley."""
from math import ceil, floor, pi, sin, tau

DOG_TROT_START = 580
DOG_TROT_END = 714
DOG_STRIDES = 5
BIRD_SPEED = .53


def trot_phase(frame):
    return tau*DOG_STRIDES*(frame-DOG_TROT_START)/(DOG_TROT_END-DOG_TROT_START)


def paw_contacts(first, last):
    # At each half-cycle one diagonal pair finishes its swing.
    stride = (DOG_TROT_END-DOG_TROT_START)/(2*DOG_STRIDES)
    start = ceil((first-DOG_TROT_START)/stride)
    end = floor((last-DOG_TROT_START)/stride)
    return (DOG_TROT_START+stride*i for i in range(start,end+1))


def wing_angle(frame, bird):
    return .13+.83*sin(frame*BIRD_SPEED+bird)


def wing_downstrokes(first, last, bird):
    # A rushing wing peaks near the fastest descent rather than at its lowest point.
    start = ceil((first*BIRD_SPEED+bird-pi)/tau)
    end = floor((last*BIRD_SPEED+bird-pi)/tau)
    return ((pi+tau*i-bird)/BIRD_SPEED for i in range(start,end+1))
