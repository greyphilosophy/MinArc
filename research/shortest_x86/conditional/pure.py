import numpy as np

t = np.memmap("tape", dtype="<u4", mode="r")
p = t & 65535
y = t >> 24
file = t >> 16 & 255
u = np.unpackbits(np.packbits(y.astype("u1"))).reshape(-1, 8)
byte = np.packbits(u, axis=1).astype("i4")
prefix = ((256 + byte) >> np.arange(8, 0, -1)).ravel()
keep = np.fromfile("omit", "u1") == 0
key = file * 256 + prefix
cnt = np.bincount((key * 2 + y)[keep], minlength=12 * 512).reshape(12, 256, 2)
loss = -np.log2(np.where(y, p + 0.5, 32767.5 - p) / 32768) / 8
price = np.bincount(key[keep], weights=loss[keep], minlength=12 * 256).reshape(12, 256)
pure = np.where(cnt.min(2) == 0, price, 0)
for i in range(12):
    print(i, pure[i].sum(), sorted(enumerate(pure[i]), key=lambda z: -z[1])[:3])
print("upper", pure.sum(), loss[keep].sum())
np.savez("pure", cnt=cnt, price=price)
