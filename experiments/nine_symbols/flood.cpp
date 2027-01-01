// Best-first search over plans: the cheapest plan that is not open yet is opened, and all plans that one exchange leads
// to are put on the list.
//
//   flood PLANS OUT [--line 0] [--lines 1] [--group WORDS] [--seconds 300] [--freeze 0] [--below 449] [--better 445]
//         [--rise 8] [--most 470] [--sweeps 3] [--steps 12] [--cost 7] [--moves 5000] [--join-moves 300000] [--soft .8]
//         [--seed 1]
//
// The price of a plan is the one of sample.cpp. A new plan waits with the price of its parent plus a share of the
// change of the quick guess, and is priced itself when its turn comes. OUT gets a line for every plan priced below
// --below: Q + J, price, quick guess, Q, pieces of walks, rings, plan.
//   --group          keeps the plans the same under a group, as in cool.cpp
//   --rise, --most   limits for the quick guess of a new plan: its rise over the parent, and its value
//   --sweeps         how often all exchanges of a plan are looked for, each time with other random prices
//   --steps, --cost  longest and dearest exchange; 9 and 6 are about three times faster and find nearly as much
#include "collect.hpp"
#include <queue>

struct Node {
  std::array<uint8_t, LOOPS> doors;             // of every orbit: in * 8 + out, 255: ring
  std::array<uint8_t, LOOPS / 8 + 1> swapped{}; // as in Joiner::Memory, one bit a loop
  std::array<uint16_t, 14> rounds;
  uint8_t count = 0; // rounds
  bool priced = false;
  float price = 0;
  uint32_t from; // plan that it was reached from
};

int main(int argc, char **argv) {
  Options option(argc, argv, 2, "flood PLANS OUT [--line N] [--seconds S] [--seed N] [--freeze ROWS] ...");
  const std::vector<Plan> plans = readPlans(option.plain[0]);
  const double length = option.number("seconds", 300), below = option.number("below", K == 7 ? 449 : 96);
  const double rise = option.number("rise", 8), most = option.number("most", K == 7 ? 470 : 115);
  const double soft = option.number("soft", .8);
  const long moves = long(option.number("moves", 5000));
  const int sweeps = int(option.number("sweeps", 3)), freeze = int(option.number("freeze", 0));
  Collector collector(option.plain[1], long(option.number("join-moves", 300000)),
                      int(option.number("better", K == 7 ? 445 : 90)));
  Random rnd;
  rnd.seed(uint64_t(option.number("seed", 1)));
  const Orbits map(option.text("group", ""));
  Exchanger x(map);
  x.maxSteps = int(option.number("steps", 12));
  x.maxCost = option.number("cost", 7);
  Joiner joiner;
  joiner.setOpen({0, 2, 5, 9, 13, 17}, 4);

  std::vector<Node> nodes;
  std::priority_queue<std::pair<float, uint32_t>, std::vector<std::pair<float, uint32_t>>, std::greater<>> waiting;
  std::unordered_set<uint64_t> met; // names of all plans on the list
  std::vector<uint64_t> key(LOOPS * 64);
  Random other;
  other.seed(12345);
  for (uint64_t &k : key) k = other.next();
  auto part = [&](int orbit, int in, int out) { return key[size_t(orbit * 64 + (in < 0 ? 63 : in * 8 + out))]; };
  auto name = [&] {
    uint64_t h = 0;
    for (int o = 0; o < map.count; o++) h ^= part(o, x.door[o][0], x.door[o][1]);
    return h;
  };

  double lowest = 1e9;
  long opened = 0, priced = 0;
  auto add = [&](uint32_t from, double expected) {
    Node n;
    for (int o = 0; o < map.count; o++) n.doors[o] = uint8_t(x.ring(o) ? 255 : x.door[o][0] * 8 + x.door[o][1]);
    n.from = from;
    waiting.push({float(expected), uint32_t(nodes.size())});
    nodes.push_back(n);
  };
  // prices the plan at hand, from the rounds of the plan that it came from
  auto rate = [&](uint32_t id, const Joiner::Memory *from) {
    if (x.trail + x.rings > Joiner::MOST || !joiner.load(x.plan())) return;
    priced++;
    Joiner::Memory m = joiner.estimate(rnd, from ? moves : 40000, from ? 1 : 1.5, .3, from);
    auto improve = [&](const Joiner::Memory &o) {
      if (o.price < m.price) m = o;
    };
    improve(joiner.estimate(rnd, moves / 2, 1.5, .3, nullptr));
    if (x.Q + m.price < lowest + 3) {
      improve(joiner.estimate(rnd, 20000, 1.5, .3, nullptr));
      const Joiner::Memory o = m;
      improve(joiner.estimate(rnd, 20000, 1, .3, &o));
    }
    Node &n = nodes[id];
    for (int l = 0; l < LOOPS; l++)
      if (m.swapped[l]) n.swapped[l / 8] |= uint8_t(1 << l % 8);
    n.priced = true;
    n.count = uint8_t(std::min(m.rounds.size(), n.rounds.size()));
    for (int i = 0; i < n.count; i++) n.rounds[i] = uint16_t(m.rounds[i]);
    n.price = float(x.Q + m.price);
    lowest = std::min<double>(lowest, n.price);
    waiting.push({n.price, id});
    if (n.price <= below) collector.add(rnd, x, n.price);
  };

  const int first = int(option.number("line", 0)), last = first + int(option.number("lines", 1));
  for (int i = first; i < last && i < int(plans.size()); i++) {
    if (!x.set(plans[i])) Orbits::fail("a plan is not the same under the group");
    if (met.insert(name()).second) add(0, 0);
  }
  const size_t starts = nodes.size();
  const double begin = seconds();
  std::vector<Exchanger::Candidate> ahead;
  while (!waiting.empty() && seconds() - begin < length) {
    const uint32_t id = waiting.top().second;
    waiting.pop();
    const Node n = nodes[id];
    for (int o = 0; o < map.count; o++) {
      const int d = n.doors[o];
      x.door[o] = {int8_t(d == 255 ? -1 : d / 8), int8_t(d == 255 ? -1 : d % 8)};
    }
    x.count();
    if (!n.priced) {
      if (id < starts) {
        rate(id, nullptr);
        continue;
      }
      const Node &p = nodes[n.from];
      Joiner::Memory from;
      from.rounds.assign(p.rounds.begin(), p.rounds.begin() + p.count);
      for (int l = 0; l < LOOPS; l++) from.swapped[l] = p.swapped[l / 8] >> l % 8 & 1;
      rate(id, &from);
      continue;
    }
    opened++;
    if (freeze) x.freeze(freeze);
    const uint64_t here = name();
    ahead.clear();
    for (int s = 0; s < sweeps; s++) {
      x.shake(rnd, 8192);
      for (int o = 0; o < map.count; o++) {
        if (!x.propose(rnd, o)) continue;
        for (const auto &c : x.candidates) {
          if (c.guess > rise || x.guess + c.guess > most) continue;
          uint64_t h = here;
          for (const auto &[k, d] : c.changes) h ^= part(k, x.door[k][0], x.door[k][1]) ^ part(k, d[0], d[1]);
          if (met.insert(h).second) ahead.push_back(c);
        }
      }
    }
    for (const auto &c : ahead) {
      const auto back = x.reverse(c);
      x.apply(c);
      add(id, n.price + soft * c.guess);
      x.apply(back);
    }
  }
  printf("%ld plans opened, %ld priced, %zu waiting; lowest price %.1f; %zu joined, Q + J:", opened, priced,
         waiting.size(), lowest, collector.plans());
  int shown = 0;
  for (auto &[total, count] : collector.totals)
    if (shown++ < 10) printf(" %d x%d", total, count);
  puts("");
}
