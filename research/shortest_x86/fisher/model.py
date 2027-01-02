"""Width-256 four-rate champion plus causal calibration and correction scaling."""
from ..capacity.models import specialize
from ..width_tiers.depth import generate
from ..word_retention.models import once

MENU = ('base', 'apm', 'fisher', 'both')


def render(name):
    if name not in MENU:
        raise ValueError(name)
    src, trie = generate('d32_fixed')
    src = specialize(once(src, '#define WIDTH 64', '#define WIDTH 256'), 64, False)
    src = once(src, '.75f*state.v[i]',
               '(i<64?0.75f:(i<128?0.875f:(i<192?0.625f:0.9375f)))*state.v[i]')
    fields = ''
    learn = ''
    if name in ('apm', 'both'):
        # Centered logit residuals. An untouched cell contributes zero.
        fields += 'float mapDelta[768][33], *cells[3], frac, calibrated;\n'
        src = once(src, 'U v=U(finalP*32768);', '''
        U binP=U(finalP*4096);
        float t=stretchOdds(binP>4095?4095:binP)+16.f;
        U slot=U(t);
        frac=t-slot;
        cells[0]=mapDelta[prefix]+slot;
        cells[1]=mapDelta[256+((prefix*8+order)&255)]+slot;
        cells[2]=mapDelta[512+(hist&255)]+slot;
        float dz=0;
        for(auto c:cells)dz+=c[0]*(1-frac)+c[1]*frac;
        dz=dz>4?4:dz< -4?-4:dz;
        gain.i=0x3f800000+int(dz*8388608);
        float odds=finalP*gain.f;
        calibrated=odds/(odds+(1-finalP));
        U v=U(calibrated*32768);''')
        learn += '''
        float residual=(y-calibrated)*.015625f;
        for(auto c:cells){c[0]+=residual*(1-frac);c[1]+=residual*frac;}
        '''
    if name in ('fisher', 'both'):
        fields += 'float curvature[8][16];\n'
        src = once(src, 'active[i]+=(y-finalP)*0.00390625f*hidden[i];', '''{
            float &d=curvature[fails&7][i];
            d=d*.99609375f+finalP*(1-finalP)*hidden[i]*hidden[i];
            Bits inv={1.f+d*.0625f};
            inv.i=0x5f3759df-(inv.i>>1);
            active[i]+=(y-finalP)*0.00390625f*hidden[i]*inv.f;
        }''')
    if fields:
        src = once(src, 'U fails=0', fields+'U fails=0')
        src = once(src, 'void learn(U y){', 'void learn(U y){'+learn)
    return src, trie
