"""Analytic steel-section inspection fixture, in the host's reply schema.

The section follows the envelope, clearance, SideStep and FlangeUnder box
cuts in the recipe. Every section segment produces a face and its edges;
mounting walls include their circular rims and blind floors.
"""
import math
import random


def steel(row):
    w, length, h, bottom, wr, hr, t = (float(row[k]) for k in
        ('W', 'L1', 'H', 'H1', 'WR', 'HR', 'T'))
    flange = row['T1'] != 'NONE'
    x = [-w/2, -w/2+.2]
    if flange:
        x.append(-(w+wr)/4)
    x += [-wr/2, wr/2]
    if flange:
        x.append((w+wr)/4)
    x += [w/2-.2, w/2]
    levels = []
    for a, b in zip(x, x[1:]):
        mid = abs((a+b)/2)
        z = bottom
        if mid < wr/2:
            z = hr
        if flange and mid > (w+wr)/4:
            z = max(z, h-float(row['T1']))
        if mid > w/2-.2:
            z = max(z, h-t)
        levels.append(z)
    polygon = [(x[0], h), (x[-1], h), (x[-1], levels[-1])]
    for i in reversed(range(len(levels))):
        polygon.append((x[i], levels[i]))
        if i:
            polygon.append((x[i], levels[i-1]))
    faces, edges = [], []
    def edge(a, b, mid=None, length=None):
        edges.append(dict(index=len(edges), name=str(len(edges)), start=a, end=b,
                          mid=mid or [(u+v)/2 for u,v in zip(a,b)],
                          length=length if length is not None else math.dist(a,b)))
    def plane(normal, point, area):
        faces.append(dict(index=len(faces), name=str(len(faces)), exact=True,
                          surface_type='plane', plane_normal=normal,
                          point=point, centroid=point[:], area=area))
    for (a,z), (b,v) in zip(polygon, polygon[1:]+polygon[:1]):
        if (a,z)==(b,v):
            continue
        normal = [0,0,1 if b>a else -1] if z==v else [1 if v<z else -1,0,0]
        # Split every longitudinal face so no test relies on one face per land.
        for low, high in ((-length/2,0),(0,length/2)):
            plane(normal, [(a+b)/2,(low+high)/2,(z+v)/2], math.hypot(b-a,v-z)*(high-low))
        for y in (-length/2,length/2):
            edge([a,y,z],[b,y,v])
        edge([a,-length/2,z],[a,length/2,z])
    area = abs(sum(a*v-b*z for (a,z),(b,v) in zip(polygon,polygon[1:]+polygon[:1])))/2
    for end in (-1,1):
        plane([0,end,0], [0,end*length/2,(h+hr)/2], area)
    radius = float(row['hole_d'])/2
    ys = [0] if row['C']=='NONE' else [-float(row['C'])/2,float(row['C'])/2]
    for a in (-float(row['B'])/2,float(row['B'])/2):
        for y in ys:
            floor = h-float(row['hole_depth']) if row['hole_depth']!='NONE' else h-float(row['T1'])
            for sign in (-1,1):
                faces.append(dict(index=len(faces), name=str(len(faces)), exact=True,
                    surface_type='cylinder', area=math.pi*radius*(h-floor),
                    centroid=[a+sign*2*radius/math.pi,y,(floor+h)/2],
                    cylinder=dict(axis=[0,0,sign], origin=[a,y,floor], radius=radius)))
            for z in (floor,h):
                edge([a+radius,y,z],[a+radius,y,z],[a-radius,y,z],2*math.pi*radius)
            if row['hole_depth']!='NONE':
                plane([0,0,1],[a,y,floor],math.pi*radius**2)
    random.Random(19).shuffle(faces)
    random.Random(23).shuffle(edges)
    body = dict(name='Block', closed=True, bbox=dict(min=[-w/2,-length/2,bottom], max=[w/2,length/2,h]))
    return {'bodies':[body]}, {'body':'Block','faces':faces}, {'body':'Block','edges':edges}
