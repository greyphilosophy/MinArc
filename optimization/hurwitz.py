"""Installed-reader finite Hurwitz members for MinArc General."""
from pathlib import Path
import subprocess

TOOL=Path(__file__).resolve().parents[1]/'core/hurwitz_codec'
TAG=b'\x03'
MODES=(1,2,3,4,7,8,15)
LIMIT=8<<20


def invoke(op,mode,n,data):
    if mode not in MODES or not 0<n<=LIMIT:
        raise ValueError('invalid Hurwitz configuration')
    result=subprocess.run([TOOL,op,str(mode),str(n)],input=data,capture_output=True)
    if result.returncode:
        raise ValueError('invalid Hurwitz stream')
    return result.stdout


def encode(data,mode):
    return TAG+bytes([mode])+invoke('c',mode,len(data),data)


def decode(packet,n):
    if len(packet)<6 or packet[:1]!=TAG:
        raise ValueError('invalid Hurwitz member')
    return invoke('d',packet[1],n,packet[2:])


def select(old,candidates):
    for packet in candidates:
        if len(packet)<len(old):
            old=packet
    return old


def choose(data,old):
    if len(old)<=6 or len(data)>LIMIT:
        return old
    winner=select(old,(encode(data,m) for m in MODES))
    if winner is not old and decode(winner,len(data))!=data:
        raise ValueError('Hurwitz replay mismatch')
    return winner
