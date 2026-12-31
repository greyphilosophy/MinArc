#pragma once

// A side model on the frozen predictor. The twelve inputs are calibrated
// probabilities after omitting one contribution from the final sum.
struct Credit {
    static constexpr int M=12, D=5*M;
    using Row=array<int,M>;
    int mask,rate;
    array<int,D> x{},weights{};
    Row last{},mean[32]{},left{};
    int cov[32][M][M]{};
    struct Column { U row=0; Row error{}; };
    vector<Column> columns;
    U previous=~0u;
    // Search signed pair expressions by cumulative residual correlation.
    int score[M][M][2]{};
    explicit Credit(int bits,int speed,U stride):mask(bits),rate(speed),columns(stride){}
    int predict(int p,const int *without,U near,U pos){
        U col=pos%columns.size(), row=pos/columns.size();
        auto &up=columns[col];
        Row d{};
        for(int j=0;j<M;j++)d[j]=(without[j]-p)/64;
        for(int j=0;j<M;j++){
            if(mask&1)x[j]=d[j]-last[j];
            if(mask&2){
                int64_t v=0;
                for(int k=0;k<M;k++)if(k!=j)v+=int64_t(cov[near][j][k])*d[k];
                x[M+j]=int(clamp<int64_t>(v/65536,-512,512));
            }
            if(mask&4){
                int e=(col&&previous==pos-1?left[j]:0)+(up.row==row?up.error[j]:0);
                x[2*M+j]=e/2;
            }
            if(mask&8)x[3*M+j]=d[j];
            if(mask&16){
                int best=0,value=0;
                for(int k=0;k<M;k++)if(k!=j)for(int sign:{0,1}){
                    int s=score[j][k][sign];
                    if(abs(s)>best){
                        best=abs(s);
                        value=(d[j]+(sign?-d[k]:d[k]))/2;
                        if(s<0)value=-value;
                    }
                }
                x[4*M+j]=value;
            }
        }
        last=d;
        int64_t sum=0;
        for(int i=0;i<D;i++)sum+=int64_t(x[i])*weights[i];
        int z=int(clamp<int64_t>(sum/4096,-3072,3072));
        // Symmetric odds multiplier (4096+z)/(4096-z).
        int64_t a=int64_t(p)*(4096+z), b=int64_t(65536-p)*(4096-z);
        return clamp(int((65536*a+(a+b)/2)/(a+b)),1,65535);
    }
    void learn(int q,const int *without,U near,U pos,int bit){
        int residual=bit*65536-q;
        for(int i=0;i<D;i++)weights[i]=clamp(weights[i]+int(int64_t(residual)*x[i]*rate/1048576),-4096,4096);
        Row centered{};
        for(int j=0;j<M;j++){
            left[j]=(bit*65536-without[j])/256;
            centered[j]=left[j]-mean[near][j];
            mean[near][j]+=centered[j]/16;
        }
        previous=pos;
        columns[pos%columns.size()]={U(pos/columns.size()+1),left};
        for(int j=0;j<M;j++)for(int k=0;k<M;k++)if(k!=j){
            if(mask&2){
                auto &v=cov[near][j][k];
                v+=(centered[j]*centered[k]-v)/16;
            }
            if(mask&16)for(int sign:{0,1}){
                auto &s=score[j][k][sign];
                int value=last[j]+(sign?-last[k]:last[k]);
                s=clamp(s+residual*value/65536,-1048576,1048576);
            }
        }
    }
};
