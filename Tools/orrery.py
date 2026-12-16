"""The tide clock. Three independent, nested mechanisms, in metres."""
from math import cos, sin, tau, radians, pi, exp
from random import Random

import bpy
from mathutils import Matrix, Vector


PIVOT = (0., 0., 5.1)
ZERO = Vector((0., 0., 0.))
Y = Vector((0., 1., 0.))


def radial(a):
    return Vector((sin(a), 0., cos(a)))


def tangent(a):
    return Vector((cos(a), 0., -sin(a)))


def turn(x=0, z=0, y=0):
    return (Matrix.Rotation(radians(y), 3, 'Y') @ Matrix.Rotation(radians(z), 3, 'Z')
            @ Matrix.Rotation(radians(x), 3, 'X'))


class Wheel:
    """Local right-handed basis. Front is -Y. Twelve o'clock points to +Z."""
    def __init__(self, group):
        self.group = group
        self.matrix = Matrix.Identity(3)
        self.vertices, self.faces, self.surface, self.materials = [], [], [], []

    def add(self, *points):
        start = len(self.vertices)
        self.vertices.extend(tuple(self.matrix @ v) for v in points)
        return start

    def face(self, material, *indices, smooth=False):
        if material not in self.materials:
            self.materials.append(material)
        self.faces.append(indices)
        self.surface.append((self.materials.index(material), smooth))

    def revolve(self, material, profile, n, origin=ZERO, smooth=False):
        # Cross sections run counterclockwise in radial/depth space.
        k = len(profile)
        start = len(self.vertices)
        for j in range(n):
            r = radial(tau*j/n)
            self.add(*(origin + r*w + Y*h for w, h in profile))
        for j in range(n):
            a, b = start + j*k, start + ((j+1) % n)*k
            for i in range(k):
                t = (i+1) % k
                self.face(material, a+i, b+i, b+t, a+t, smooth=smooth)

    def band(self, material, r, width, depth, y=0., n=144, origin=ZERO):
        a, b = r-width/2, r+width/2
        c, d = y-depth/2, y+depth/2
        e = min(width, depth)*.21
        self.revolve(material, [(a+e,c), (b-e,c), (b,c+e), (b,d-e),
                                (b-e,d), (a+e,d), (a,d-e), (a,c+e)], n, origin)

    def cord(self, material, r, gauge, y=0., n=144, origin=ZERO, sides=6):
        self.revolve(material, [(r + gauge*cos(tau*j/sides), y + gauge*sin(tau*j/sides))
                                for j in range(sides)], n, origin, True)

    def globe(self, material, center, radius, n=12, depth=1.):
        p, q = center+Y*(radius*depth), center-Y*(radius*depth)
        pole = self.add(p, q)
        prev = None
        for k in range(1, n//2):
            a = pi*k/(n//2)
            base = center+Y*(radius*depth*cos(a))
            ring = self.add(*(base+radial(tau*j/n)*(radius*sin(a)) for j in range(n)))
            for i in range(n):
                j = (i+1) % n
                if prev is None:
                    self.face(material, pole, ring+i, ring+j, smooth=True)
                else:
                    self.face(material, prev+i, ring+i, ring+j, prev+j, smooth=True)
                if k == n//2-1:
                    self.face(material, pole+1, ring+j, ring+i, smooth=True)
            prev = ring

    def wire(self, material, path, gauge, sides=5):
        # Parallel transport the tube basis along the curve.
        ref = Y
        for j, center in enumerate(path):
            axis = (path[min(j+1, len(path)-1)] - path[max(0, j-1)]).normalized()
            if abs(ref.dot(axis)) > .999:
                ref = axis.orthogonal()
            normal = axis.cross(ref).normalized()
            ref = normal.cross(axis)
            ring = self.add(*(center + (ref*cos(tau*i/sides)+normal*sin(tau*i/sides))*gauge
                              for i in range(sides)))
            if j:
                for u in range(sides):
                    v = (u+1) % sides
                    self.face(material, ring-sides+u, ring-sides+v, ring+v, ring+u, smooth=True)
            else:
                self.face(material, *reversed(range(ring, ring+sides)))
        self.face(material, *range(ring, ring+sides))

    def lance(self, material, a, root, tip, width, relief, y=0., shoulder=.34):
        u, v, w = radial(a), tangent(a), Y*y
        mid = u*(root + shoulder*(tip-root)) + w
        b = self.add(u*root+w, mid+v*width, u*tip+w, mid-v*width, mid-Y*relief, mid+Y*relief)
        for i in range(4):
            j = (i+1) % 4
            self.face(material, b+i, b+j, b+4)
            self.face(material, b+j, b+i, b+5)

    def stroke(self, material, a, r, length, width, y, depth):
        u, v = radial(a), tangent(a)
        m = u*r+Y*y
        b = self.add(*(m+u*(x*length/2)+v*(z*width/2)+Y*(t*depth/2)
                       for t in (-1, 1) for x, z in ((-1,-1), (-1,1), (1,1), (1,-1))))
        self.face(material, b, b+1, b+2, b+3)
        self.face(material, b+7, b+6, b+5, b+4)
        for i in range(4):
            j = (i+1) % 4
            self.face(material, b+i, b+i+4, b+j+4, b+j)

    def finish(self):
        mesh = bpy.data.meshes.new('Orrery_' + self.group)
        mesh.from_pydata(self.vertices, [], self.faces)
        for name in self.materials:
            mesh.materials.append(bpy.data.materials.get(name))
        for polygon, (index, smooth) in zip(mesh.polygons, self.surface):
            polygon.material_index = index
            polygon.use_smooth = smooth
        mesh.update()
        obj = bpy.data.objects.new(mesh.name, mesh)
        obj['group'] = self.group
        obj.location = PIVOT
        bpy.context.collection.objects.link(obj)
        return obj


def calendar():
    w = Wheel('Clock')
    w.band('Bronze', 2.898, .274, .155, n=192)
    w.band('Black', 2.894, .164, .164, n=192)
    w.band('Gold', 2.775, .048, .189, n=192)
    w.band('Gold', 3.022, .064, .196, n=192)
    w.cord('Bronze', 3.097, .023, n=192)
    w.cord('Gold', 2.548, .021, n=192)
    for sign in (-1,1):
        w.cord('Sun', 2.8, .009, sign*.082, n=192)
        w.cord('Gold', 2.99, .01, sign*.08, n=192)
        for i in range(144):
            if i % 12:
                length = (.127 if i % 6 == 0 else .097 if i % 3 == 0 else .052)
                w.stroke('Ivory' if i % 3 == 0 else 'Gold', tau*i/144, 2.954-length/2,
                         length, .023 if i % 3 == 0 else .012, sign*.084, .008)

    for i in range(12):
        a = tau*i/12
        u, v = radial(a), tangent(a)
        # Eight-faced compass needles with inset enamel bearings.
        end = 3.68 if i%3 == 0 else 3.46
        w.lance('Gold', a, 2.439, end, .156, .124, shoulder=.454)
        w.lance('Gold', a+tau/24, 2.975, 3.326, .07, .065)
        for sign in (-1,1):
            w.lance('Bronze', a+sign*tau/48, 3.011, 3.185, .037, .038)
            w.lance('Gold', a+sign*.028, 3.014, end-.255, .047, .047)
        bearing = u*2.894
        w.band('Gold', .158, .044, .244, n=24, origin=bearing)
        w.globe('Jade', bearing, .146, 20, 1.27)
        for sign in (-1,1):
            w.cord('Gold', .106, .013, sign*.131, 20, bearing)
            w.globe('Sun' if i%3 == 0 else 'Ivory', bearing+Y*(sign*.185), .042, 10, .43)

        # Paired cast scrolls and cusped tracery, joined to a second bearing.
        for sign in (-1,1):
            path = []
            for k in range(18):
                t = k/17
                r = .203*exp(-1.84*t)
                phi = 2.35*pi*t
                path.append(u*(2.625+.63*r*sin(phi))+v*(sign*(.256-r*cos(phi))))
            w.wire('Gold', path, .017)
            w.globe('Gold', path[-1], .033, 8)
            path = [radial(a+sign*(tau/24)*(k/10))*(2.539+.223*sin(pi*k/10))
                    for k in range(11)]
            w.wire('Bronze', path, .025)
        w.lance('Gold', a+tau/24, 2.449, 2.778, .093, .082, shoulder=.3)
        w.globe('Glow', radial(a+tau/24)*2.55, .046, 10, 2.18)
    return w.finish()


def ecliptic():
    w = Wheel('Dial')
    for i, (r, frame) in enumerate(((2.309, turn(31, 14, -22)), (1.967, turn(-13, -48, 24)))):
        w.matrix = frame
        w.band('Jade' if i == 0 else 'Iron', r, .104, .092)
        for side in (-1,1):
            w.cord('Gold', r+side*.047, .019, -.039)
            w.cord('Bronze', r+side*.047, .017, .039)
        w.cord('Sun' if i == 0 else 'Gold', r, .008, -.047)
        for k in range(72):
            a = tau*k/72
            if k%18 == 0:
                c = radial(a)*r
                w.globe(('Ivory', 'Bronze', 'Black', 'Jade')[(k//18+i)%4], c, .123, 20)
                w.cord('Gold', .151, .018, n=24, origin=c)
                w.cord('Gold', .106, .011, -.063, 24, c)
                w.globe('Glow', c-Y*.12, .025, 10)
            elif k%3 == 0:
                w.lance('Gold', a, r-.106, r+.106, .042, .075, shoulder=.5)
            else:
                w.stroke('Gold', a, r, .082, .011, 0., .103)
    return w.finish()


def firmament():
    w = Wheel('Heart')
    w.globe('Jade', ZERO, .914, 80)
    w.band('Bronze', 1.013, .096, .154)
    w.cord('Sun', .965, .041)
    w.cord('Gold', 1.064, .02)
    w.cord('Gold', 1.307, .012)
    for j in range(48):
        a = j*tau/48
        if j%6 == 0:
            end = 1.745 if j%12 == 0 else 1.595
            w.lance('Gold', a, .999, end, .108, .114)
            w.globe('Sun', radial(a)*1.307, .049, 12, 2.36)
        elif j%3 == 0:
            w.lance('Bronze', a, 1., 1.431, .062, .077)
        else:
            w.lance('Gold', a, 1.031, 1.217, .031, .04)
        if j%3 == 0:
            for side in (-1, 1):
                path = [radial(a+side*(pi/16)*(t/12)**.8)*(1.067+.24*sin(pi*t/24))
                        for t in range(13)]
                w.wire('Gold', path, .013)
    w.matrix = turn(49, 5, 23)
    w.band('Gold', .915, .029, .076)
    w.band('Black', .927, .014, .046)
    for j in range(48):
        w.globe('Ivory' if j%4 == 0 else 'Gold', radial(tau*j/48)*.935, .012, 8)
    for angle in range(0,180,36):
        w.matrix = turn(49, 5, 23) @ turn(y=angle) @ turn(x=90)
        w.cord('Gold', .915, .009, n=96, sides=5)

    # Star maps formed by independent brass inlays just above the enamel.
    w.matrix = Matrix.Identity(3)
    rng = Random(380)
    for sign in (-1,1):
        for j in range(6):
            previous = None
            for k in range(6):
                a = tau*j/6 + rng.uniform(-.2,.2) + k*.072
                d = .18 + .211*k + rng.uniform(-.071,.071)
                normal = radial(a)*sin(d) + Y*(sign*cos(d))
                w.globe('Glow' if k%3 == 1 else 'Ivory', normal*.92, .026 if k%3 == 1 else .014, 8)
                if previous is not None:
                    w.wire('Gold', [previous.lerp(normal, t*.2).normalized()*.923 for t in range(6)], .005)
                previous = normal
    return w.finish()


def build():
    """Link the three meshes into the active collection, preserving kinetic pivots."""
    return calendar(), ecliptic(), firmament()
