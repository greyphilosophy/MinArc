#pragma once
#include "learner.h"
namespace study {
// Evaluation only. Transcribe the detector, not the original model.
// All three arms use the same order-one count predictor.
struct Reference {
    double fast=2,slow=2;
    U age=4096,count=0;
    bool observe(double z){
        fast=fast*.96875+z*.03125;
        slow=slow*.998046875+z*.001953125;
        if(age){--age;return false;}
        if(fast>slow+1.85){
            slow=fast;++count;age=4096;
            return true;
        }
        return false;
    }
};
struct Fixed { U count=0;bool observe(double){return false;} };
}
