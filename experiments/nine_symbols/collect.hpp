// Joins good plans for real, each of them once, and writes them down.
#pragma once
#include "exchange.hpp"
#include "joiner.hpp"

class Collector {
public:
  std::map<int, int> totals; // how many plans have which Q + J
  int best = 1 << 20;        // lowest Q + J

  // moves: annealing moves in a run of the joiner; plans with Q + J up to `better` are tried much longer
  Collector(const std::string &file, long moves_, int better_)
      : out(file, std::ios::app), moves(moves_), better(better_) {}

  size_t plans() const { return known.size(); }
  // Q + J, or 0 if the plan was here before with a price as low, or cannot be joined
  int add(Random &rnd, const Exchanger &x, double price) {
    const Plan p = x.plan();
    auto [it, fresh] = known.emplace(likeness(p), price);
    if (!fresh && it->second <= price) return 0;
    it->second = price;
    if (!joiner.load(p)) return 0;
    Joining j;
    joiner.join(rnd, moves, 3, j);
    for (int i = 0; i < 4 && x.Q + j.letters <= better; i++) joiner.join(rnd, 4 * moves, 2, j);
    if (j.letters == Joining::NONE) return 0;
    const int total = x.Q + j.letters;
    const std::string s = build(p, j);
    if (long(s.size()) != BASE + total || permutationsIn(s) != factorial(N)) return 0; // rare, see build()
    totals[total]++;
    best = std::min(best, total);
    char head[100];
    snprintf(head, sizeof head, "%d %.1f %.1f %d %d %d ", total, price, x.guess, x.Q, x.trail, x.rings);
    out << head << p.text() << std::endl;
    return total;
  }

private:
  std::ofstream out;
  long moves;
  int better;
  Joiner joiner;
  std::unordered_map<uint64_t, double> known; // lowest price by likeness
};
