"""Independently cross-check four tangents by summing 272 fresh adjoints."""

from measure import *


def adjoint():
    s = (RS / "reverse.cpp").read_text().replace('"raw15"', '"transfer/raw15"')
    s = s.replace(
        "U prev=0,fail=0;",
        """static unsigned char omit[N];
    static double miss[16][17];
    static const unsigned masks[]={448,11283,3073,0,0,8192,16900,16452,50116,17348,16384,16836,0,16868,37868,0,17249};
    FILE *skip=fopen("omit","rb");
    if(!skip||fread(omit,1,N,skip)!=N)return 9;
    U prev=0,fail=0;""",
    )
    s = s.replace(
        "back+=ax;",
        """if(fails&1)miss[r][k]+=ax*((y-pr)*rate);
                    back+=ax*(((masks[k]>>r)&1)?2.:.75);""",
    )
    s = s.replace("(pr-y)/std::log(2.)", "(omit[t]?0.:(pr-y)/std::log(2.))")
    s = s.replace(
        "    fprintf(stderr",
        """    for(auto &row:miss){
        for(double v:row)printf("%.15g ",v);
        puts("");
    }
    fprintf(stderr""",
    )
    P("adjoint.cpp").write_text(s)
    run(
        "reverse.compile",
        [
            "g++",
            "-O3",
            "-march=native",
            "-ffp-contract=off",
            "adjoint.cpp",
            "-o",
            "adjoint",
        ],
    )
    with open("adjoint.txt", "w") as f:
        run("reverse", ["./adjoint", "cache/signals", "cache/levels"], stdout=f)


if __name__ == "__main__":
    adjoint()
