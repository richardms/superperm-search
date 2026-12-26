#pragma once
#include <algorithm>
#include <map>
#include <stdexcept>
#include <string>
namespace mixed_price_detail {
struct Fibres {
  int k[840][6];
  Fibres() {
    std::map<std::string, int> ids;
    int n[840]{}, i = 0;
    std::string z = "1234567";
    do {
      for (char c = '1'; c <= '7'; ++c) {
        auto y = z;
        y.erase(y.find(c), 1);
        auto t = std::min_element(y.begin(), y.end());
        std::rotate(y.begin(), t, y.end());
        int j = ids.emplace(y, int(ids.size())).first->second;
        if (j >= 840 || n[j] >= 6)
          throw std::logic_error("price fibre overflow");
        k[j][n[j]++] = i;
      }
      ++i;
    } while (std::next_permutation(z.begin() + 1, z.end()));
    for (int j : n)
      if (j != 6) throw std::logic_error("price fibre missing");
  }
};
inline int clip(int a) { return a < 0 ? 0 : a; }
constexpr int unit = 1024;

// No correctness assumption on the optimiser is needed. Every acceptance
// goes through these exact tests on an explicit NONNEGATIVE vector.
inline bool certified(const Fibres& f, const int* w, const unsigned char* used,
                      int cap, int* receipt) {
  int y[720], total = 0;
  for (int i = 0; i < 720; i++) {
    y[i] = used[i] ? 0 : clip(w[i]);
    total += y[i];
  }
  if (total <= cap) return false;
  // Repair every overfull fibre using decreases only.
  for (auto& a : f.k) {
    int excess =
        y[a[0]] + y[a[1]] + y[a[2]] + y[a[3]] + y[a[4]] + y[a[5]] - 6 * unit;
    if (excess <= 0) continue;
    total -= excess;
    if (total <= cap) return false;
    int share = excess / 6;
    for (int i : a) {
      int d = std::min(share, y[i]);
      y[i] -= d;
      excess -= d;
    }
    for (int i : a)
      if (excess) {
        int d = std::min(excess, y[i]);
        y[i] -= d;
        excess -= d;
      }
  }
  // Independent verification. Never trust incremental totals to reject.
  int sum = 0;
  for (int i = 0; i < 720; i++) {
    if (y[i] < 0 || y[i] > 6 * unit || (used[i] && y[i]))
      throw std::logic_error("invalid price");
    sum += y[i];
  }
  if (sum != total) throw std::logic_error("price sum");
  for (auto& a : f.k)
    if (y[a[0]] + y[a[1]] + y[a[2]] + y[a[3]] + y[a[4]] + y[a[5]] > 6 * unit)
      throw std::logic_error("overfull fibre");
  if (receipt) std::copy_n(y, 720, receipt);
  return sum > cap;
}

// Demand in rows, even if every row may be chosen independently.
inline int required(const unsigned char* used, int stop, int* receipt,
                    int phases = 4) {
  static const Fibres f;
  int best = 0;

  int w[720], l[840]{};
  for (int i = 0; i < 720; i++) w[i] = used[i] ? -1000000 : unit;
  constexpr int sweeps[] = {8, 15, 35, 70};
  constexpr int add[] = {650, 760, 1640, 3350};
  constexpr int alpha[] = {220, 252, 255, 255};
  for (int phase = 0; phase < phases; phase++) {
    // Cyclic coordinate relaxation. Increasing the regularised target and
    // all seven multipliers on a class by compensating amounts leaves w
    // unchanged. Every l[j] stays nonnegative, so w <= 1024 + 7*6400.
    for (int& e : l) e += add[phase];
    for (int k = 0; k < sweeps[phase]; k++)
      for (int j = 0; j < 840; j++) {
        auto& a = f.k[j];
        int s = clip(w[a[0]]) + clip(w[a[1]]) + clip(w[a[2]]) + clip(w[a[3]]) +
                clip(w[a[4]]) + clip(w[a[5]]) - 6 * unit;
        // Use floor division explicitly for negative values in C++17.
        int q = s * alpha[phase] + 512;
        int d = std::max(-l[j], q >= 0 ? q / 1024 : -((1023 - q) / 1024));
        l[j] += d;
        w[a[0]] -= d;
        w[a[1]] -= d;
        w[a[2]] -= d;
        w[a[3]] -= d;
        w[a[4]] -= d;
        w[a[5]] -= d;
      }
    if (certified(f, w, used, best, receipt)) {
      best = 0;
      for (int j = 0; j < 720; j++) best += receipt[j];
      if (best > stop * 6 * unit) break;
    }
  }
  return (best + 6 * unit - 1) / (6 * unit);
}
}  // namespace mixed_price_detail
