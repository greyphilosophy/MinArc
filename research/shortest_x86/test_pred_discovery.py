"""Exercise the generated prediction code with all 4096 base probabilities."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from pred_discovery import header


class Discovery(unittest.TestCase):
    def test_control(self):
        code=header([0]*6)
        self.assertIn('for(int k=1;k<14;k++)',code)
        self.assertNotIn('previous=',code)

    def test_adapters(self):
        keys=[[1,0,4096,8,1,0],[2,2,6,8,1,0],[3,1024,2048,1024,5,1],[4,1280,2048,1024,4,1]]
        source='using U=unsigned;\n'
        for mode,a,b,cut,shift,bias in keys:
            code=header([mode,a,b,cut,shift,bias])
            fragment=code.split('U v=U(prob*4096);')[1].split('    void learn')[0]
            learn=code.split('    void learn(U y){')[1].split('float e=')[0]
            source+=f"""
int test{mode}(){{
    U previous=0, last=0;
    auto forecast=[&](U v,U *f){{{fragment};
    for(U i=0;i<8192;i++){{
        U p=(i*2017)%4096,y=(i>>3)&1;
        U f[8]={{}};f[7]=1u<<(i%8);
        U pred=forecast(p,f);
        U h={mode}==2?i%8:{mode}==3?last%2048:last;
        U q=p>=2048?4095-p:p;
        U v=q;
        if(h>={a}&&h<{b}&&q<{cut})v+={bias}+(q>>{shift});
        if(pred!=(p>=2048?4095-v:v))return 1;
        last=q+2048*(y^(p>>11));
        {learn}
    }}
    return 0;
}}
"""
        source+='int main(){return test1()||test2()||test3()||test4();}'
        with tempfile.TemporaryDirectory() as folder:
            exe=Path(folder)/'adapters'
            subprocess.run(['g++','-std=c++17','-x','c++','-','-o',exe],input=source,text=True,check=True)
            subprocess.run([exe],check=True)
