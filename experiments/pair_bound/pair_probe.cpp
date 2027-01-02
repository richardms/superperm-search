// Isolated proposal of nonnegative weights. This program never decides an option.
// Input consists of masks made from fixed words, with no path enumerator.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <functional>
#include <iostream>
#include <vector>
using namespace std;
constexpr int N = 720;
using Vec = array<double, N>;
struct Edge {
    vector<int> items;
    double price = 0;
};
vector<Edge> read_edges(int count) {
    vector<Edge> edges(count);
    for (auto &e : edges) {
        int n;
        cin >> n;
        assert(n > 0 && n <= 30);
        e.items.resize(n);
        for (auto &c : e.items) {
            cin >> c;
            assert(c >= 0 && c < N);
        }
    }
    return edges;
}

int main() {
    int n, r, s, steps, k;
    while (cin >> n >> r >> s >> steps >> k) {
        assert(n > 0 && n <= 720 && r > 0 && k > 0 && k <= 7 && s >= k && steps > 0);
        auto circles = read_edges(r), supports = read_edges(s);
        Vec w{}, next{}, sum{}, g{}, best{};
        w.fill(1. / 6);
        next = w;
        double threshold = 5, bar = 5, top = -1000;
        // Maximise sum of weights less the k largest whole-support
        // costs. Evaluate stricter parent deductions separately in Python.
        for (int it = 1; it <= steps; ++it) {
            g.fill(1);
            for (auto &e : circles) {
                double v = -1;
                for (int i : e.items)
                    v += next[i];
                e.price = max(0., e.price + 0.075 * v);
                if (e.price > 0)
                    for (int i : e.items)
                        g[i] -= e.price;
            }
            double total = 0;
            for (auto &e : supports) {
                double v = -bar;
                for (int i : e.items)
                    v += next[i];
                e.price = min(1., max(0., e.price + 0.012 * v));
                total += e.price;
                if (e.price > 0)
                    for (int i : e.items)
                        g[i] -= e.price;
            }
            double x = max(0., threshold + 0.012 * (total - k));
            bar = 2 * x - threshold;
            threshold = x;
            for (int i = 0; i < n; ++i) {
                double y = max(0., min(1., w[i] + 0.075 * g[i]));
                next[i] = 2 * y - w[i];
                w[i] = y;
                sum[i] += y;
            }
            if (it % 100)
                continue;
            Vec q{}, maxima{};
            maxima.fill(100.);
            for (auto &e : circles) {
                double v = 0;
                for (int i : e.items)
                    v += sum[i];
                for (int i : e.items)
                    maxima[i] = max(maxima[i], v);
            }
            double score = 0;
            for (int i = 0; i < n; ++i) {
                q[i] = sum[i] / maxima[i];
                score += q[i];
            }
            sum.fill(0);
            vector<double> values;
            for (auto &e : supports) {
                double v = 0;
                for (int i : e.items)
                    v += q[i];
                values.push_back(v);
            }
            partial_sort(values.begin(), values.begin() + k, values.end(), greater<double>());
            for (int j = 0; j < k; ++j)
                score -= values[j];
            if (score > top) {
                top = score;
                best = q;
            }
        }
        for (int i = 0; i < n; ++i)
            cout << (i ? " " : "") << llround(best[i] * 1000000);
        cout << endl;
    }
}
