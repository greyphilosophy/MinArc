#pragma once
// Causal move-to-front dictionary. Codes 1..255 address the state BEFORE
// the word. Only exact ASCII letter runs participate. Zero quotes ESC.
static Bytes dictionary(const Bytes &src,bool undo,U limit){
    constexpr B esc=27;
    auto letter=[](B c){return (c|32)>='a' && (c|32)<='z';};
    deque<string> words;
    Bytes out;
    for(U i=0;i<src.size();){
        string word;
        if(undo && src[i]==esc){
            require(++i<src.size());
            U id=src[i++];
            if(!id){out.push_back(esc);continue;}
            require(id<=words.size());
            word=words[id-1];
        }else if(letter(src[i])){
            U start=i++;
            while(i<src.size()&&letter(src[i]))++i;
            if(i-start<4||i-start>48){
                out.insert(out.end(),src.begin()+start,src.begin()+i);
                continue;
            }
            word.assign(src.begin()+start,src.begin()+i);
        }else{
            if(!undo && src[i]==esc){out.push_back(esc);out.push_back(0);++i;continue;}
            out.push_back(src[i++]);
            continue;
        }
        auto it=find(words.begin(),words.end(),word);
        if(!undo && it!=words.end()){
            out.push_back(esc);out.push_back(1+distance(words.begin(),it));
        }else{
            require(out.size()+word.size()<=limit);
            out.insert(out.end(),word.begin(),word.end());
        }
        if(it!=words.end())words.erase(it);
        words.push_front(move(word));
        if(words.size()>255)words.pop_back();
    }
    require(out.size()<=limit);
    return out;
}

// Extend high-confidence raster seeds through flat margins and bridge
// same-stride fragments. Keep the exact complement as ordinary bytes.
static vector<Span> refine(const Bytes &src,const vector<Span> &plan){
    vector<Span> seeds,result;
    auto flat=[&](U a,U b){
        U score=0;
        for(U i=a;i<b;i++)score+=src[i]==0||src[i]==255;
        return 2*score>=b-a;
    };
    for(auto s:plan)if(s.width){
        if(s.width>=8 && !seeds.empty()){
            auto &p=seeds.back();
            if(s.width==p.width && s.begin-p.end<=32768 && flat(p.end,s.begin)){
                p.end=s.end;continue;
            }
        }
        seeds.push_back(s);
    }
    U cursor=0;
    for(U i=0;i<seeds.size();i++){
        auto s=seeds[i];
        if(s.width>=8){
            U stop=i+1<seeds.size()?seeds[i+1].begin:src.size();
            while(s.begin-cursor>=1024 && flat(s.begin-1024,s.begin))s.begin-=1024;
            while(stop-s.end>=1024 && flat(s.end,s.end+1024))s.end+=1024;
            s.end-=(s.end-s.begin)%s.width;
        }
        if(cursor<s.begin)result.push_back({cursor,s.begin,0});
        result.push_back(s);
        cursor=s.end;
    }
    if(cursor<src.size())result.push_back({cursor,U(src.size()),0});
    return result.size()<=17?result:plan;
}

// Produce only the OCX1 stream with the original teacher updates.
static Bytes onlyExpert(const Bytes &raw){
    memset(weights,0,sizeof(weights));
    Bytes data(pad);data.insert(data.end(),raw.begin(),raw.end());
    vector<Cell> cells(1<<25);vector<U> last(1<<21);
    auto expert=make_unique<Experts>();
    AC teacher,stream;
    online_model<false>(data,teacher,cells,last,expert.get(),&stream);
    return finish(stream);
}
