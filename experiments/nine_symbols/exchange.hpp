// Exchanges that turn one plan into another, and a quick guess of Q + J.
//
// An exchange takes away one link between two rows and grows a chain of new doors until every row is closed again. The
// chains are grown like shortest paths, cheapest first, and the best of them are then priced exactly.
//
// Under a group the same exchange is made at all images of a loop at once. The elements of the group rename the
// letters, and some of them may also read the string backwards. The search works with one loop of each orbit; without
// symmetry the group has one element.
#pragma once
#include "plan.hpp"

// The loops up to a group.
//
// An element that only renames and leaves a loop in its place turns it round, so that such a loop can have no row: it
// stays a ring. An element that reads backwards can leave a loop in its place too ("half" loop). The row of such a loop
// is its own mirror image: the way in decides the way out.
struct Orbits {
  struct Element {
    Letters to; // letter i is called to[i]
    bool back;  // and the string is read backwards
    bool operator<(const Element &o) const { return back != o.back ? back < o.back : to < o.to; }
  };
  struct Place { // one end of a link between rows
    int16_t orbit;
    int8_t side; // 0: way in, 1: way out; a half loop has side 0 only
    int8_t door;
  };
  std::vector<Element> group; // group[0] is the identity
  std::vector<int> order;     // of every element
  int count = 0;              // orbits
  std::vector<int> own;       // the loop that stands for an orbit
  std::vector<int> many;      // loops of every orbit
  std::vector<char> half;
  std::vector<std::array<int8_t, K>> flip; // where its mirror takes the doors of a half loop
  std::vector<std::array<int, K>> next;    // orbit behind every door
  std::array<int, LOOPS> orbitOf, elementOf;
  std::array<char, LOOPS> back; // does the element of this loop read backwards? Never so in an orbit of half loops
  std::array<std::array<int8_t, K>, LOOPS> doorOf; // door of a loop that belongs to a door of its orbit's own loop

  // generators: words of K digits, separated by commas; an r behind a word stands for reading backwards
  explicit Orbits(const std::string &generators = "") {
    Element unit{{}, false};
    std::iota(unit.to.begin(), unit.to.end(), 0);
    group.push_back(unit);
    std::map<Element, int> number{{unit, 0}};
    auto after = [](const Element &g, const Element &h) { // first h, then g
      Element x{{}, g.back != h.back};
      for (int i = 0; i < K; i++) x.to[i] = g.to[h.to[i]];
      return x;
    };
    std::vector<Element> made;
    std::stringstream words(generators);
    for (std::string w; std::getline(words, w, ',');) {
      Element g{{}, w.size() == size_t(K) + 1 && w.back() == 'r'};
      if (g.back) w.pop_back();
      std::string sorted = w;
      std::sort(sorted.begin(), sorted.end());
      if (sorted != std::string("0123456").substr(0, K)) fail("a generator must be a word of all letters: " + w);
      for (int i = 0; i < K; i++) g.to[i] = int8_t(w[i] - '0');
      made.push_back(g);
    }
    for (size_t i = 0; i < group.size(); i++)
      for (const Element &g : made) {
        const Element x = after(g, group[i]);
        if (number.emplace(x, int(group.size())).second) group.push_back(x);
      }
    std::stable_partition(group.begin(), group.end(), [](const Element &g) { return !g.back; });
    for (const Element &g : group) {
      int k = 1;
      for (Element x = g; x.back || x.to != unit.to; x = after(g, x)) k++;
      order.push_back(k);
    }
    orbitOf.fill(-1);
    for (int l = 0; l < LOOPS; l++)
      if (orbitOf[l] < 0) addOrbit(l);
    const LoopTable &table = loops();
    next.resize(count);
    beyond.resize(count);
    for (int o = 0; o < count; o++)
      for (int d = 0; d < K; d++) {
        const int m = table.next[own[o]][d], e = table.back[own[o]][d];
        next[o][d] = orbitOf[m];
        const int there = int(std::find(doorOf[m].begin(), doorOf[m].end(), e) - doorOf[m].begin());
        for (int side = 0; side < 2; side++) {
          const Place a = place(orbitOf[m], back[m] ? side : 1 - side, there), b = place(o, side, d);
          beyond[o][side][d] = a;
          if (a.orbit == b.orbit && a.side == b.side && a.door == b.door) beyond[o][side][d].orbit = -1;
        }
      }
  }
  int size() const { return int(group.size()); }
  bool turned(int orbit) const { return many[orbit] * (half[orbit] ? 2 : 1) < size(); } // its loops stay rings
  // The other end of a link. Its orbit is -1 if the link is its own mirror image: the walk comes back along itself.
  const Place &other(int orbit, int side, int door) const { return beyond[orbit][side][door]; }
  [[noreturn]] static void fail(const std::string &why) {
    fprintf(stderr, "%s\n", why.c_str());
    exit(2);
  }

private:
  std::vector<std::array<std::array<Place, K>, 2>> beyond;

  Place place(int orbit, int side, int door) const {
    if (half[orbit] && side) return {int16_t(orbit), 0, flip[orbit][door]};
    return {int16_t(orbit), int8_t(side), int8_t(door)};
  }
  void addOrbit(int l) {
    const LoopTable &table = loops();
    // the two letters that a door exchanges
    auto pair = [&](int loop, int d) {
      const Letters &x = table.order[loop];
      return std::pair<int, int>(x[(d + K - 1) % K], x[(d + K - 2) % K]);
    };
    own.push_back(l);
    many.push_back(0);
    half.push_back(0);
    flip.push_back({});
    int inPlace = 0;
    for (int g = 0; g < size(); g++) {
      const Element &e = group[g];
      Letters x = table.order[l];
      for (auto &c : x) c = e.to[c];
      if (e.back) std::reverse(x.begin(), x.end());
      const int m = table.find(x).first;
      if (orbitOf[m] >= 0 && m != l) continue;
      std::array<int8_t, K> doors{};
      for (int d = 0; d < K; d++) {
        const auto [a, b] = pair(l, d);
        for (int f = 0; f < K; f++) {
          const auto [u, v] = pair(m, f);
          if ((u == e.to[a] && v == e.to[b]) || (v == e.to[a] && u == e.to[b])) doors[d] = int8_t(f);
        }
      }
      if (m == l) {
        inPlace++;
        if (e.back) {
          half.back() = 1;
          flip.back() = doors;
        }
      }
      if (orbitOf[m] >= 0) continue;
      orbitOf[m] = count;
      elementOf[m] = g;
      back[m] = e.back;
      doorOf[m] = doors;
      many.back()++;
    }
    if (inPlace > 2) half.back() = 0;
    count++;
  }
};

class Exchanger {
public:
  using Doors = std::array<int8_t, 2>; // way in and way out, -1: ring
  struct Change {
    int orbit;
    Doors doors;
  };
  struct Candidate {
    std::vector<Change> changes; // new doors
    int Q, trail, rings;         // and what they change
    double guess;
  };
  const Orbits &map;
  std::vector<Doors> door;         // doors of every orbit's own loop
  std::vector<char> frozen;        // orbits that keep their doors
  int Q = 0, trail = 0, rings = 0; // cost of the rows, pieces of the closed walks, rings; for the whole plan
  double guess = 0;                // quick guess of Q + J
  int maxSteps = 12;               // longest chain
  size_t maxLabels = 600;          // the search for chains ends with so many unfinished ones
  double maxCost = 7, noise = .1;  // dearest chain, and how far the prices in a chain wobble
  std::vector<Candidate> candidates;

  explicit Exchanger(const Orbits &orbits)
      : map(orbits), door(orbits.count, RING_DOORS), frozen(orbits.count, 0), seen(orbits.count, 0),
        rated(orbits.count, 0), bestLabel(size_t(orbits.count) * 16, -1), stamp(orbits.count, {0, 0}),
        fresh(orbits.count, RING_DOORS) {
    wobble.fill(0);
    for (char h : map.half) halves = halves || h;
    thaw();
    count();
  }

  // false if the plan is not the same under the whole group
  bool set(const Plan &p) {
    for (int o = 0; o < map.count; o++) door[o] = {p.in[map.own[o]], p.out[map.own[o]]};
    count();
    const Plan q = plan();
    return q.in == p.in && q.out == p.out;
  }
  Plan plan() const {
    Plan p;
    for (int l = 0; l < LOOPS; l++) {
      const Doors &d = door[map.orbitOf[l]];
      if (d[0] < 0) continue;
      p.in[l] = map.doorOf[l][d[map.back[l]]];
      p.out[l] = map.doorOf[l][d[1 - map.back[l]]];
    }
    return p;
  }
  bool ring(int o) const { return door[o][0] < 0 && door[o][1] < 0; }
  // random rows for all loops that are not frozen: follows random doors until nothing fits, then takes back what is not
  // closed
  void scramble(Random &rnd) {
    bool some = false;
    for (int tries = 0; tries < 1000 && !some; tries++) { // a small gap may have no closed walk at all
      tryScramble(rnd);
      for (int o = 0; o < map.count; o++) some = some || (!ring(o) && !frozen[o]);
    }
  }
  // nothing keeps its doors any more, but for the loops that the group turns
  void thaw() {
    for (int o = 0; o < map.count; o++) frozen[o] = map.turned(o);
  }
  // keeps the doors of all closed walks with this many rows; 0: of all walks. Nothing else
  void freeze(int rows) {
    thaw();
    const Plan p = plan();
    for (int o = 0; o < map.count; o++) {
      if (ring(o)) continue;
      int n = 0, l = map.own[o];
      do {
        l = loops().next[l][p.out[l]];
        n++;
      } while (l != map.own[o]);
      frozen[o] = !rows || n == rows;
    }
  }
  void count() {
    std::vector<int> all(map.count);
    std::iota(all.begin(), all.end(), 0);
    const Tally t = tally(all, all);
    Q = t.Q;
    trail = t.trail;
    rings = t.rings;
    guess = START + t.Q + t.weight;
  }
  // new random prices for some doors
  void shake(Random &rnd, int times) {
    for (int i = 0; i < times; i++) wobble[rnd.below(int(wobble.size()))] = float(noise * (rnd.unit() * 1.6 - .4));
  }
  // exchanges that start at a random loop, or at this one; fills candidates
  int propose(Random &rnd) { return propose(rnd, rnd.below(map.count)); }
  int propose(Random &rnd, int s) {
    candidates.clear();
    if (ring(s) || frozen[s]) return 0;
    const End first{s, map.half[s] ? 0 : 1};
    const Orbits::Place &link = map.other(s, first.side, door[s][first.side]);
    const End second{link.orbit, link.side};
    grow(first, second, 0, NOWHERE, rnd);
    std::vector<Chain> whole, parts;
    std::vector<float> spent;
    for (const Closing &c : closings) { // the cheapest first
      if (c.whole && whole.size() < 10) whole.push_back(chainTo(c));
      if (c.whole || parts.size() == 3) continue;
      parts.push_back(chainTo(c));
      spent.push_back(c.cost);
    }
    for (const Chain &c : whole) price(first, second, c, {});
    for (size_t i = 0; i < parts.size(); i++) { // the chain ended at a mirror, so that the other end needs its own
      saved.clear();
      End left = second;
      open(first);
      const bool fits = follow(first, left, parts[i]) && left.orbit >= 0;
      if (fits) { // grow() wants the doors as they were
        const Doors now = door[second.orbit], old = before(second.orbit);
        door[second.orbit][second.side] = old[second.side];
        if (map.half[second.orbit]) door[second.orbit] = old;
        grow(second, NOWHERE, spent[i], first, rnd);
        door[second.orbit] = now;
      }
      restore();
      if (!fits) continue;
      std::vector<Chain> rest;
      for (size_t k = 0; k < closings.size() && k < 4; k++) rest.push_back(chainTo(closings[k]));
      for (const Chain &c : rest) price(first, second, parts[i], c);
    }
    return int(candidates.size());
  }
  void apply(const Candidate &c) {
    for (const Change &d : c.changes) door[d.orbit] = d.doors;
    Q += c.Q;
    trail += c.trail;
    rings += c.rings;
    guess += c.guess;
  }
  // the candidate that leads back
  Candidate reverse(const Candidate &c) const {
    Candidate r{{}, -c.Q, -c.trail, -c.rings, -c.guess};
    for (const Change &d : c.changes) r.changes.push_back({d.orbit, door[d.orbit]});
    return r;
  }
  // takes one of the candidates at a temperature; true if the plan changed
  bool step(Random &rnd, double temperature) {
    if (!propose(rnd)) return false;
    const int i = choose(rnd, temperature);
    if (i < 0) return false;
    apply(candidates[i]);
    return true;
  }
  int choose(Random &rnd, double temperature) const {
    double sum = 1;
    for (const Candidate &c : candidates) sum += std::exp(-c.guess / temperature);
    double r = rnd.unit() * sum - 1;
    int pick = -1;
    for (size_t i = 0; i < candidates.size() && r > 0; i++) {
      r -= std::exp(-candidates[i].guess / temperature);
      pick = int(i);
    }
    return pick;
  }

private:
  static constexpr Doors RING_DOORS{-1, -1};
  // Weights of the guess, fitted to real joinings: small pieces cost more letters than large ones, and a ring without
  // another ring beside it is dearer.
  static constexpr double START = 6, SMALL = 1.1, MIDDLE = 1.25, LARGE = .15, RING = 1.65, LONELY = 1.3;
  static constexpr double MIDDLE_TO = K == 7 ? 150 : K == 6 ? 40 : 10, LARGE_FROM = K == 7 ? 260 : K == 6 ? 90 : 25;
  static constexpr double RING_IN_CHAIN = 1.3; // price of a ring while a chain grows
  static constexpr int STRANDS = K - 1, WAYS = factorial(STRANDS);
  static double weight(int words) {
    if (words <= MIDDLE_TO) return MIDDLE;
    if (words >= LARGE_FROM) return LARGE;
    return MIDDLE + (LARGE - MIDDLE) * (words - MIDDLE_TO) / (LARGE_FROM - MIDDLE_TO);
  }

  // Along a closed walk K-1 strands run side by side, and every row puts them in another order that depends on its cost
  // alone. The cycles of the order after one turn are the pieces of the walk. Orders are kept by number.
  struct StrandTable {
    std::vector<std::array<uint8_t, STRANDS>> order;
    std::vector<std::array<uint16_t, K>> after; // after a row of this cost
    StrandTable() : after(WAYS) {
      std::array<uint8_t, STRANDS> x;
      std::map<std::array<uint8_t, STRANDS>, int> number;
      for (int w = 0; w < WAYS; w++) {
        unrank(w, STRANDS, x.data());
        number[x] = w;
        order.push_back(x);
      }
      for (int w = 0; w < WAYS; w++)
        for (int cost = 0; cost < K; cost++) {
          const int v = K - cost;
          for (int j = 0; j < STRANDS; j++) {
            int from = v == K  ? (j ? j - 1 : STRANDS - 1)
                       : j < v ? j + STRANDS - v
                       : j > v ? j - v - 1
                               : STRANDS - 1 - v;
            x[j] = order[w][from];
          }
          after[w][cost] = uint16_t(number.at(x));
        }
    }
  };
  static const StrandTable &strands() {
    static const StrandTable table;
    return table;
  }

  struct Tally {
    int Q = 0, trail = 0, rings = 0;
    double weight = 0;
  };
  struct End { // a row that needs a door on this side
    int orbit, side;
    bool operator==(const End &o) const { return orbit == o.orbit && side == o.side; }
  };
  static constexpr End NOWHERE{-1, 0};
  struct Label {
    int orbit;
    int8_t side; // needs a door on this side
    int8_t door; // on the other side, if it was a ring; -1: a row that keeps its other door
    int8_t step; // door that the loop before chose, -1: it gave up its row
    int parent;
    float cost;
  };
  struct Closing {
    float cost;
    int label, door; // -1: gives up its row
    bool whole;      // no end is left open
  };
  struct Step {
    End at;
    int door;
  };
  using Chain = std::vector<Step>;
  const StrandTable &strand = strands();
  std::array<float, 8192> wobble;
  std::vector<int> seen, rated;
  int seenStamp = 0, ratedStamp = 0, chainStamp = 0;
  std::vector<Label> labels;
  std::vector<Closing> closings;
  std::vector<int> bestLabel, touched, layer, nextLayer;
  std::vector<std::array<int, 2>> stamp; // which doors the chain at hand has changed,
  std::vector<Doors> fresh;              // and to what
  std::vector<Change> saved;
  bool halves = false; // are there half loops?

  void put(End a, int d) { // a half loop changes on both sides
    door[a.orbit][a.side] = int8_t(d);
    if (map.half[a.orbit]) door[a.orbit][1 - a.side] = d < 0 ? int8_t(-1) : map.flip[a.orbit][d];
  }
  // can this loop never have a row with this door?
  bool barred(int o, int d) const { return map.half[o] && map.flip[o][d] == d; }

  void tryScramble(Random &rnd) {
    for (int o = 0; o < map.count; o++)
      if (!frozen[o]) door[o] = RING_DOORS;
    for (int first = 0; first < map.count; first++) {
      if (!ring(first) || frozen[first]) continue;
      for (int way = map.half[first] ? 0 : 1; way >= 0; way--) // from its way out, then from its way in
        for (End a{first, way}; door[a.orbit][a.side] < 0;) {
          int free[K], n = 0;
          for (int d = 0; d < K; d++) {
            if (d == door[a.orbit][1 - a.side] || barred(a.orbit, d)) continue;
            const Orbits::Place &k = map.other(a.orbit, a.side, d);
            if (k.orbit < 0 || (k.orbit != a.orbit && door[k.orbit][k.side] < 0 &&
                                door[k.orbit][1 - k.side] != k.door && !frozen[k.orbit] && !barred(k.orbit, k.door)))
              free[n++] = d;
          }
          if (!n) break;
          const int d = free[rnd.below(n)];
          const Orbits::Place &k = map.other(a.orbit, a.side, d);
          put(a, d);
          if (k.orbit < 0) break;
          const bool closed = !ring(k.orbit) || map.half[k.orbit];
          put({k.orbit, k.side}, k.door);
          if (closed) break;
          a = {k.orbit, 1 - k.side};
        }
    }
    for (bool again = true; again;) {
      again = false;
      for (int o = 0; o < map.count; o++) {
        if ((door[o][0] < 0) == (door[o][1] < 0)) continue;
        again = true;
        const int side = door[o][0] < 0;
        const Orbits::Place &k = map.other(o, side, door[o][side]);
        if (k.orbit >= 0) put({k.orbit, k.side}, -1);
        door[o] = RING_DOORS;
      }
    }
    count();
  }

  // pieces of the closed walk through an orbit's own loop, with all its images
  void trace(int first, Tally &t) {
    int way = 0, small = 0, rows = 0, loopsOfAll = 0, l = map.own[first];
    do {
      const int o = map.orbitOf[l];
      if (seen[o] != seenStamp) {
        seen[o] = seenStamp;
        loopsOfAll += map.many[o];
      }
      const int cost = turn(door[o][0], door[o][1]);
      small += cost == 1; // such a row has a small piece of its own
      way = strand.after[way][cost];
      l = loops().next[l][map.doorOf[l][door[o][1 - map.back[l]]]];
      rows++;
    } while (map.orbitOf[l] != first || map.back[l]); // from here on the walk repeats itself, renamed
    const int times = map.order[map.elementOf[l]];
    const int copies = loopsOfAll / (rows * times);
    std::array<uint8_t, STRANDS> one = strand.order[way], all = one;
    for (int i = 1; i < times; i++)
      for (auto &x : all) x = one[x];
    int cycles = 0;
    double sum = times * small * SMALL;
    unsigned done = 0;
    for (int j = 0; j < STRANDS; j++) {
      if (done >> j & 1) continue;
      int length = 0;
      for (int z = j; !(done >> z & 1); z = all[z]) {
        done |= 1u << z;
        length++;
      }
      cycles++;
      sum += weight(length * rows * times);
    }
    t.trail += copies * (cycles + times * small);
    t.weight += copies * sum;
  }
  // everything that depends on the doors of these orbits; near: those that are or were rings
  Tally tally(const std::vector<int> &changed, const std::vector<int> &near) {
    Tally t;
    seenStamp++;
    ratedStamp++;
    for (int o : changed) {
      if (ring(o)) {
        t.rings += map.many[o];
        continue;
      }
      t.Q += map.many[o] * turn(door[o][0], door[o][1]);
      if (seen[o] != seenStamp) trace(o, t);
    }
    auto rate = [&](int o) {
      if (rated[o] == ratedStamp) return;
      rated[o] = ratedStamp;
      if (!ring(o)) return;
      bool lonely = true;
      for (int d = 0; d < K && lonely; d++) lonely = !ring(map.next[o][d]);
      t.weight += map.many[o] * (RING + (lonely ? LONELY : 0));
    };
    for (int o : near) {
      rate(o);
      for (int d = 0; d < K; d++) rate(map.next[o][d]);
    }
    return t;
  }

  // cost of a row with these doors on this side and on the other
  struct CostTable {
    std::array<std::array<std::array<int8_t, K>, K>, 2> of;
    CostTable() {
      for (int a = 0; a < K; a++)
        for (int b = 0; b < K; b++) of[0][a][b] = of[1][b][a] = int8_t(turn(a, b));
    }
  };
  const CostTable costs;
  int rowCost(int side, int here, int there) const { return costs.of[side][here][there]; }
  // door on this side after the changes of the chain at hand
  int now(int o, int side) const { return stamp[o][side] == chainStamp ? fresh[o][side] : door[o][side]; }
  // notes the doors that the chain up to this label has changed
  void markChain(int label) {
    chainStamp++;
    auto note = [&](int o, int side, int d) {
      stamp[o][side] = chainStamp;
      fresh[o][side] = int8_t(d);
      if (!map.half[o] && d >= 0) return;
      stamp[o][1 - side] = chainStamp;
      fresh[o][1 - side] = d < 0 ? int8_t(-1) : map.flip[o][d];
    };
    for (int q = label; labels[q].parent >= 0; q = labels[q].parent) {
      const Label &before = labels[labels[q].parent];
      const int d = labels[q].step;
      note(before.orbit, before.side, d);
      if (d < 0) continue;
      const Orbits::Place &k = map.other(before.orbit, before.side, d);
      note(k.orbit, k.side, k.door);
    }
  }
  // Chains from one open end. They close at the other one, or at a mirror: then the other end stays open. The chains
  // keep away from the end `taken`. Afterwards closings is sorted.
  void grow(End start, End target, float spent, End taken, Random &rnd) {
    const int shift = rnd.below(int(wobble.size()));
    const float scale = float(rnd.unit());
    auto extra = [&](int o, int d) { return scale * wobble[size_t(shift + o * 7 + d) % wobble.size()]; };
    for (int x : touched) bestLabel[x] = -1;
    touched.clear();
    labels.clear();
    closings.clear();
    nextLayer.clear();
    auto stateOf = [](int o, int side, int d) { return o * 16 + side * 8 + (d < 0 ? 7 : d); };
    auto add = [&](int o, int side, int d, int step, int parent, float cost) {
      if (cost > maxCost) return;
      int &best = bestLabel[stateOf(o, side, d)];
      if (best >= 0 && cost >= labels[best].cost - 1e-6f) return;
      if (best < 0) touched.push_back(stateOf(o, side, d));
      best = int(labels.size());
      nextLayer.push_back(best);
      labels.push_back({o, int8_t(side), int8_t(d), int8_t(step), parent, cost});
    };
    auto close = [&](float cost, int label, int d, bool whole) {
      if (cost <= maxCost) closings.push_back({cost, label, d, whole || target.orbit < 0});
    };
    add(start.orbit, start.side, -1, -1, -1, spent);
    for (int steps = 0; steps < maxSteps && !nextLayer.empty(); steps++) {
      layer.swap(nextLayer);
      nextLayer.clear();
      for (int x : layer) {
        if (labels.size() > maxLabels) break;
        const Label here = labels[x];
        const int m = here.orbit, side = here.side;
        if (bestLabel[stateOf(m, side, here.door)] != x || (steps && End{m, side} == start)) continue;
        markChain(x);
        const bool was = !ring(m), half = halves && map.half[m];
        if (was && stamp[m][side] == chainStamp) continue;
        const int there = half ? -1 : was ? now(m, 1 - side) : here.door;
        if (!half && there < 0) continue;
        const int old = was ? rowCost(side, door[m][side], half ? door[m][1 - side] : there) : 0;
        for (int d = 0; d < K; d++) {
          if (d == there || (was && d == door[m][side]) || (half && barred(m, d))) continue;
          float cost = here.cost + float(rowCost(side, d, half ? map.flip[m][d] : there) - old) + extra(m, d);
          const Orbits::Place &k = map.other(m, side, d);
          const int l = k.orbit, e = k.door, s = k.side;
          if (l < 0) {
            close(cost, x, d, false);
            continue;
          }
          if (l == m || frozen[l] || stamp[l][s] == chainStamp || End{l, s} == taken) continue;
          const bool halfThere = halves && map.half[l];
          if (halfThere && barred(l, e)) continue;
          if (ring(l)) { // gets a row
            cost -= float(RING_IN_CHAIN);
            if (halfThere)
              close(cost + float(turn(e, map.flip[l][e])), x, d, false);
            else if (stamp[l][1 - s] != chainStamp)
              add(l, 1 - s, e, d, x, cost);
            continue;
          }
          const int exit = halfThere ? map.flip[l][e] : now(l, 1 - s);
          if (exit < 0 || exit == e) continue;
          cost += float(rowCost(s, e, exit) - rowCost(s, door[l][s], halfThere ? door[l][1 - s] : exit));
          const Orbits::Place &b = map.other(l, s, door[l][s]); // led there so far, and needs another door
          if (End{l, s} == target)
            close(cost, x, d, true);
          else if (b.orbit < 0)
            close(cost, x, d, false);
          else
            add(b.orbit, b.side, -1, d, x, cost);
        }
        if (!was || !x || m == target.orbit || (!half && stamp[m][1 - side] == chainStamp)) continue;
        const float cost = here.cost + float(RING_IN_CHAIN - old) + extra(m, 6); // gives up its row
        const Orbits::Place b = half ? Orbits::Place{-1, 0, 0} : map.other(m, 1 - side, there);
        const End left{b.orbit, b.side};
        if (b.orbit < 0)
          close(cost, x, -1, false);
        else if (!(left == start) && !(left == taken))
          add(left.orbit, left.side, -1, -1, x, cost);
      }
    }
    std::sort(closings.begin(), closings.end(), [](const Closing &a, const Closing &b) { return a.cost < b.cost; });
  }
  Chain chainTo(const Closing &c) const {
    Chain chain{{{labels[c.label].orbit, labels[c.label].side}, c.door}};
    for (int q = c.label; labels[q].parent >= 0; q = labels[q].parent) {
      const Label &before = labels[labels[q].parent];
      chain.push_back({{before.orbit, before.side}, labels[q].step});
    }
    std::reverse(chain.begin(), chain.end());
    return chain;
  }

  // Changes for a moment: keep() notes the doors, restore() brings them back.
  void keep(int o) {
    for (const Change &d : saved)
      if (d.orbit == o) return;
    saved.push_back({o, door[o]});
  }
  Doors before(int o) const {
    for (const Change &d : saved)
      if (d.orbit == o) return d.doors;
    return door[o];
  }
  void restore() {
    for (const Change &d : saved) door[d.orbit] = d.doors;
  }
  // takes away a door at the other end of a link; false if it is not there
  bool letGo(const Orbits::Place &k) {
    keep(k.orbit);
    if (door[k.orbit][k.side] != k.door) return false;
    put({k.orbit, k.side}, -1);
    return true;
  }
  void open(End a) { // takes away a link
    const Orbits::Place &k = map.other(a.orbit, a.side, door[a.orbit][a.side]);
    keep(a.orbit);
    if (k.orbit >= 0) letGo(k);
    put(a, -1);
  }
  // Makes the changes of a chain from an open end; false if it does not fit. second is the other open end, and becomes
  // NOWHERE when the chain reaches it.
  bool follow(End at, End &second, const Chain &chain) {
    for (size_t i = 0; i < chain.size(); i++) {
      const bool last = i + 1 == chain.size();
      const int m = at.orbit, d = chain[i].door;
      if (!(chain[i].at == at) || door[m][at.side] >= 0) return false;
      if (d < 0) { // gives up its row
        const int w = door[m][1 - at.side];
        if (m == second.orbit) return false;
        keep(m);
        door[m] = RING_DOORS;
        if (map.half[m]) return last;
        if (w < 0) return false;
        const Orbits::Place &k = map.other(m, 1 - at.side, w);
        if (k.orbit < 0) return last;
        if (!letGo(k)) return false;
        at = {k.orbit, k.side};
        continue;
      }
      if (door[m][1 - at.side] == d || barred(m, d)) return false;
      keep(m);
      put(at, d);
      const Orbits::Place &k = map.other(m, at.side, d);
      if (k.orbit < 0) return last;
      const int l = k.orbit, s = k.side;
      if (barred(l, k.door)) return false;
      keep(l);
      const bool half = map.half[l];
      if (End{l, s} == second) {
        if (!half && (door[l][1 - s] < 0 || door[l][1 - s] == k.door)) return false;
        put(second, k.door);
        second = NOWHERE;
        return last;
      }
      if (ring(l)) {
        put({l, s}, k.door);
        if (half) return last;
        at = {l, 1 - s};
        continue;
      }
      const int w = door[l][s];
      if (w < 0 || (!half && door[l][1 - s] == k.door)) return false;
      const Orbits::Place &b = map.other(l, s, w);
      put({l, s}, k.door);
      if (b.orbit < 0) return last;
      if (!letGo(b)) return false;
      at = {b.orbit, b.side};
    }
    return false;
  }
  // do the changed rows lead to each other?
  bool sound() const {
    for (const Change &c : saved) {
      const Doors &d = door[c.orbit];
      if ((d[0] < 0) != (d[1] < 0)) return false;
      if (d[0] < 0) continue;
      if (d[0] == d[1] || (map.half[c.orbit] && map.flip[c.orbit][d[0]] != d[1])) return false;
      for (int side = 0; side < 2; side++) {
        const Orbits::Place &k = map.other(c.orbit, side, d[side]);
        if (k.orbit >= 0 && door[k.orbit][k.side] != k.door) return false;
      }
    }
    return true;
  }
  // makes an exchange for a moment: does it close, and what does it change? The chain `two` starts from the second end
  void price(End first, End second, const Chain &one, const Chain &two) {
    saved.clear();
    open(first);
    bool good = follow(first, second, one);
    if (good && !two.empty()) {
      const End start = second;
      second = NOWHERE;
      good = start.orbit >= 0 && follow(start, second, two);
    }
    good = good && second.orbit < 0 && sound();
    Candidate made{{}, 0, 0, 0, 0};
    Tally after;
    std::vector<int> changed, flipped;
    for (const Change &c : saved) {
      changed.push_back(c.orbit);
      made.changes.push_back({c.orbit, door[c.orbit]});
      if ((c.doors[0] < 0) != (door[c.orbit][0] < 0)) flipped.push_back(c.orbit);
    }
    if (good) after = tally(changed, flipped);
    restore();
    if (!good) return;
    const Tally old = tally(changed, flipped);
    made.Q = after.Q - old.Q;
    made.trail = after.trail - old.trail;
    made.rings = after.rings - old.rings;
    made.guess = made.Q + after.weight - old.weight;
    candidates.push_back(std::move(made));
  }
};
