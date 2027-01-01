"""Deterministic divisive clustering in integer log-count space."""


def discover(rows, depth):
    points = []
    for row in rows:
        point = [0]*256
        for x,n in row:
            point[x] = n.bit_length()
        points.append(point)
    labels = bytearray(len(rows))

    def split(ids,level,code):
        if level==depth or len(ids)<2:
            for i in ids:
                labels[i] = code << (depth-level)
            return
        def mean(group):
            return [sum(col)*256//len(group) for col in zip(*(points[i] for i in group))]
        def far(center):
            return max(ids,key=lambda i:sum((256*x-y)**2 for x,y in zip(points[i],center)))
        left = mean([far(mean(ids))])
        right = mean([far(left)])
        last = None
        for _ in range(12):
            axis = [a-b for a,b in zip(left,right)]
            offset = sum(a*a-b*b for a,b in zip(left,right))
            a,b = [],[]
            for i in ids:
                score = sum(x*y for x,y in zip(points[i],axis))
                (a if 512*score>=offset else b).append(i)
            if not a or not b or a==last:
                break
            last = a
            left,right = mean(a),mean(b)
        if a and b:
            split(a,level+1,2*code)
            split(b,level+1,2*code+1)
        else:
            for i in ids:
                labels[i] = code << (depth-level)
    split(list(range(len(rows))),0,0)
    return bytes(labels)
