// Each alarm can be used at most once. Match the earliest compatible
// candidate, skipping only alarms too early for every remaining reference.
#include "reference.h"
using namespace study;

template<class Detector>
vector<int> alarms(const Bytes& data, Detector gate) {
    Model model;
    vector<int> events;
    int index = 0;
    for (U symbol : data) {
        if (gate.observe(model.byte<0>(symbol))) {
            events.push_back(index);
            ++model.epoch;
        }
        ++index;
    }
    return events;
}

int matches(const vector<int>& a, const vector<int>& b, int tolerance) {
    size_t j = 0;
    int count = 0;
    for (int x : a) {
        while (j < b.size() && b[j] < x - tolerance) ++j;
        if (j < b.size() && b[j] <= x + tolerance) {
            ++count;
            ++j;
        }
    }
    return count;
}

int main(int argc, char** argv) {
    if (argc == 2 && string(argv[1]) == "--test") {
        if (matches({0,1},{0},1) != 1 || matches({1},{0,2},1) != 1 ||
            matches({1,3},{0,2},1) != 2 || matches({1,3},{0,2},0) != 0 ||
            matches({},{1},0) != 0 || matches({2},{0,1,2},0) != 1) return 1;
        return 0;
    }
    if (argc < 2) return 1;
    for (int i = 1; i < argc; ++i) {
        Bytes data = readfile(argv[i]);
        if (data.empty() || data.size() > 10000000) return 2;
        auto a = alarms(data, Reference{});
        for (string name : {"policy","refined","signedrule"}) {
            Rule r;
            ifstream file(name);
            if (!(file >> r.a >> r.b >> r.sign >> r.threshold >> r.pause) ||
                r.a <= 0 || r.b < 0 || r.sign < -1 || r.sign > 1 ||
                !isfinite(r.threshold)) return 3;
            auto b = alarms(data, Gate{r});
            cout << argv[i] << " " << name << " " << a.size() << " " << b.size();
            for (int t : {0,32,256}) cout << " " << matches(a,b,t);
            cout << endl;
        }
    }
    stats();
}
