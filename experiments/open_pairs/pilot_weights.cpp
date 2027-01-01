// Emit the actual cold-start (f) weights for replay by the #377 pilot.
// Input per line: remaining non-support rows, then visited class IDs.
#define main open_pairs_main
#include "open_pairs.cpp"
#undef main
#include <iostream>
int main() {
    build();
    string line;
    while (getline(cin,line)) {
        istringstream input(line);
        int left, id;
        need(bool(input >> left) && left >= 0, "missing row budget");
        uint8_t vis[720]{};
        while (input >> id) {
            need(0 <= id && id < 720 && !vis[id], "invalid class");
            vis[id] = 1;
        }
        vector<int> eligible;
        for (int i=0; i<504; ++i) {
            int hits = 0;
            for (int x : scl[i]) hits += vis[x];
            if (hits <= 1) eligible.push_back(i);
        }
        need(eligible.size() >= 7, "fails support count");
        Weights wt;
        int used;
        wt.run(vis, eligible.data(), int(eligible.size()), LMAIN, float(left)+.01f, used, LE);
        cout << wt.spare(left);
        for (int q : wt.q) cout << ' ' << q;
        cout << '\n';
    }
}
