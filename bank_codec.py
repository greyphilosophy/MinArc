"""Streaming bridge to the deterministic, file-local predictor bank."""
from pathlib import Path
import struct
import subprocess

SIZES = struct.Struct('<6I')
REQUEST = struct.Struct('<BBII')
TAGS = range(128,134)


class Bank:
    def __enter__(self):
        self.worker = subprocess.Popen([Path(__file__).resolve().parent/'core'/'bank'],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        return self

    def __exit__(self, exc, *_):
        with self.worker as proc:
            if exc:
                proc.kill()
            else:
                proc.stdin.close()
                if proc.wait():
                    raise ValueError('bank worker failed')

    def read(self, size):
        data = self.worker.stdout.read(size)
        if len(data) != size:
            raise ValueError('short or invalid bank stream')
        return data

    def send(self, op, path, n, data):
        self.worker.stdin.write(REQUEST.pack(op, path, n, len(data)))
        self.worker.stdin.write(data)
        self.worker.stdin.flush()

    def encode(self, data, force=None):
        if force is not None and force not in range(6):
            raise ValueError('unknown path')
        self.send(0, 255 if force is None else force, len(data), data)
        sizes = SIZES.unpack(self.read(SIZES.size))
        tag = self.read(1)
        want = sizes.index(min(sizes)) if force is None else force
        if tag[0] != 128+want:
            raise ValueError('wrong bank selection')
        return tag + self.read(sizes[want]-1), sizes

    def observe(self, data):
        self.send(1, 0, len(data), data)
        if self.read(1) != bytes(1):
            raise ValueError('bank update failed')

    def decode(self, packet, n):
        if not packet or packet[0] not in TAGS:
            raise ValueError('unknown bank tag')
        self.send(2, packet[0]-128, n, packet[1:])
        return self.read(n)
