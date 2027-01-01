# . stream/env.sh : addresses of the labels for stream/play.c
export $(python3 -c "
import sys; sys.path[:0] = ['stream']; import program as p; s = p.program()[1]; print('GO=%x WAIT=%x HIT=%x' % (s['go'], s['wait'], s['hit']))")
