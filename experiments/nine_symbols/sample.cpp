// Annealing over plans with the joining inside.
//
//   sample PLANS OUT [--line 0] [--group WORDS] [--seconds 900] [--hot 2.4] [--cold .7] [--freeze 0] [--below 449]
//          [--better 445] [--moves 5000] [--join-moves 300000] [--soft .8] [--seed 1]
//
// Starts from a plan of PLANS. Every plan that an exchange leads to gets its rounds improved for a moment (--moves),
// and Q + letters in rounds + guess for the open string is its price. Whenever a plan priced below --below is taken, it
// is joined for real. OUT gets a line for each of them: Q + J, price, quick guess, Q, pieces of walks, rings, plan.
//   --group   keeps the plans the same under a group, as in cool.cpp. The temperatures are for one loop too
//   --freeze  keeps the closed walks of so many rows
//   --better  plans with Q + J up to this are joined with much more effort
//   --soft    share of the quick guess in the choice among the exchanges; the price decides the rest
#include "collect.hpp"

int main(int argc, char **argv) {
  Options option(argc, argv, 2, "sample PLANS OUT [--seconds S] [--seed N] [--hot T] [--cold T] [--freeze ROWS] ...");
  const std::vector<Plan> plans = readPlans(option.plain[0]);
  const size_t line = size_t(option.number("line", 0));
  if (line >= plans.size()) Orbits::fail("no such plan");
  const Orbits map(option.text("group", ""));
  const double length = option.number("seconds", 900), hot = option.number("hot", 2.4) * map.size(),
               cold = option.number("cold", .7) * map.size();
  const double below = option.number("below", K == 7 ? 449 : 96), soft = option.number("soft", .8);
  const long moves = long(option.number("moves", 5000));
  Collector collector(option.plain[1], long(option.number("join-moves", 300000)),
                      int(option.number("better", K == 7 ? 445 : 90)));
  Random rnd;
  rnd.seed(uint64_t(option.number("seed", 1)));

  Exchanger x(map);
  if (!x.set(plans[line])) Orbits::fail("the plan is not the same under the group");
  if (option.number("freeze", 0) > 0) x.freeze(int(option.number("freeze", 0)));
  x.shake(rnd, 8192);
  Joiner joiner;
  joiner.setOpen({0, 2, 5, 9, 13, 17}, 4);

  // Most plans come up again and again, above all when it is cold. Their prices are kept.
  std::unordered_map<uint64_t, Joiner::Memory> priced;
  auto name = [&] {
    uint64_t h = 0;
    for (int o = 0; o < map.count; o++) {
      const auto [in, out] = x.door[o];
      uint64_t z = uint64_t((o * (K + 1) + in + 1) * (K + 1) + out + 2) * 0x9E3779B97F4A7C15ull;
      h += (z ^ (z >> 31)) * 0xC2B2AE3D27D4EB4Full;
    }
    return h;
  };
  Joiner::Memory now;
  double price = 0, lowest = 1e9;
  bool current = false; // is `price` the price of the plan at hand?
  long tried = 0, taken = 0;
  const double begin = seconds();
  double temperature = hot;
  for (long i = 0;; i++) {
    if (!(i & 15)) {
      const double part = (seconds() - begin) / length;
      if (part >= 1) break;
      temperature = hot * std::pow(cold / hot, std::min(1., part * 1.1));
      x.shake(rnd, 32);
    }
    if (!x.propose(rnd)) continue;
    const bool few = x.trail + x.rings <= Joiner::MOST; // otherwise the quick guess decides alone
    const double share = few ? soft : 1;
    const int pick = x.choose(rnd, temperature / share);
    if (pick < 0) continue;
    if (!few) {
      x.apply(x.candidates[pick]);
      current = false;
      continue;
    }
    if (!current) {
      if (!joiner.load(x.plan())) continue;
      now = joiner.estimate(rnd, 40000, 1.5, .3, nullptr);
      price = x.Q + now.price;
      current = true;
    }
    const Exchanger::Candidate next = x.candidates[pick], back = x.reverse(next);
    x.apply(next);
    tried++;
    // the choice among the exchanges has used part of the quick guess already
    const double limit = price + share * next.guess - temperature * std::log(rnd.unit() + 1e-300);
    auto [old, fresh] = priced.try_emplace(name());
    Joiner::Memory &then = old->second;
    const bool again = !fresh && rnd.below(50); // one in fifty is priced again, since the prices have some noise
    if (!again) {
      if (!joiner.load(x.plan())) {
        x.apply(back);
        continue;
      }
      auto improve = [&](const Joiner::Memory &m) {
        if (m.price < then.price) then = m;
      };
      improve(joiner.estimate(rnd, moves, 1, .3, &now));
      if (x.Q + then.price > limit) improve(joiner.estimate(rnd, moves / 2, 1.5, .3, nullptr));
      if (x.Q + then.price < lowest + 3 && x.Q + then.price <= limit) { // a good one: look closer
        improve(joiner.estimate(rnd, 20000, 1.5, .3, nullptr));
        const Joiner::Memory from = then;
        improve(joiner.estimate(rnd, 20000, 1, .3, &from));
      }
    }
    if (x.Q + then.price > limit) {
      x.apply(back);
      continue;
    }
    taken++;
    now = then;
    price = x.Q + now.price;
    lowest = std::min(lowest, price);
    if (price <= below) collector.add(rnd, x, price); // does nothing for a plan that it has
  }
  printf("%ld plans tried, %zu different, %ld taken; lowest price %.1f; %zu joined, Q + J:", tried, priced.size(),
         taken, lowest, collector.plans());
  int shown = 0;
  for (auto &[total, count] : collector.totals)
    if (shown++ < 10) printf(" %d x%d", total, count);
  puts("");
}
