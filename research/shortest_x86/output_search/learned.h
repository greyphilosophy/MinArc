// Online grammar over completed big-endian words. No instruction labels.
typedef struct {
    U votes[3], types[3], last, where;
} Production;

static U strongest(const U *v) {
    U k=0;
    for (U j=1;j<3;++j) if (v[j]>v[k]) k=j;
    return k;
}

static U grammar(U *h, U n, U pos, U field, U phase, U a) {
    static Production rules[65536];
    static U freq[65536], recent[3], successor[16384];
    static U left, depth, head, kind, history, phrase, lastOperand;
    if (!phase && pos) {
        // After seeing three successors, vote for the most familiar
        // candidate boundary. This decision never revises an earlier parse.
        if (pos>=8) {
            U candidates[3]={freq[recent[1]],freq[recent[0]],freq[field]};
            U k=strongest(candidates);
            ++rules[recent[2]].votes[k];
        }
        ++freq[field];
        recent[2]=recent[1]; recent[1]=recent[0]; recent[0]=field;
        if (!left) {
            successor[phrase]=field;
            history=(history<<HISTORY) ^ field;
            phrase=hash(history)&16383;
            head=field;
            Production *p=&rules[head];
            left=strongest(p->votes);
            kind=strongest(p->types);
            depth=0;
        } else {
            Production *p=&rules[head];
            if (p->where) {
                // Literal, position-relative or stable upper-byte class.
                U relation=field==p->last ? 0 :
                    ((field+pos-p->last-p->where)&65535)==0 ? 1 : 2;
                if (relation!=2 || (field>>8)==(p->last>>8))
                    ++p->types[relation];
            }
            p->last=lastOperand=field;
            p->where=pos;
            --left;
            ++depth;
        }
    }
    Production *p=&rules[head];
    U predicted=kind==0 ? p->last : kind==1 ?
        (p->last+p->where-pos-2)&65535 : p->last&0xff00;
    U role=(phase<<24)|(depth<<20)|(kind<<16);
    U next=successor[phrase];
    h[n++]=role|head;
    h[n++]=role|(RELATION ? predicted : (field-lastOperand)&65535);
    h[n++]=(a<<24)|(left ? predicted : next);
    return n;
}
