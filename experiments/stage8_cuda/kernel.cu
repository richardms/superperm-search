// Stage 8 only. A warp expands one parent. No recursive device stacks.
#include "state.hpp"
#include <cuda_runtime.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <iostream>
#include <sstream>

namespace s8 {
#define CUDA_OK(expr)                                                                                   \
    do {                                                                                                \
        const auto code_ = (expr);                                                                      \
        if (code_ != cudaSuccess)                                                                       \
            throw std::runtime_error(std::string(#expr) + " -> " + cudaGetErrorString(code_));          \
    } while (0)
static constexpr U allLanes = 0xffffffffu;
__constant__ Rules cfg;
__device__ __forceinline__ U broadcast(U x, int lane) { return __shfl_sync(allLanes, x, lane); }
__device__ __forceinline__ int countBits(U outside, U occupied) {
    U n = __popc(outside & ~occupied);
#if __CUDA_ARCH__ >= 800
    return __reduce_add_sync(allLanes, n);
#else
#pragma unroll
    for (int k = 16; k; k >>= 1)
        n += __shfl_xor_sync(allLanes, n, k);
    return n;
#endif
}
// A support is eligible iff fewer than two of its classes are occupied.
// Lanes 0..15 contribute the flags. Lanes 0..22 accumulate the 720-bit union.
template <bool early>
__device__ __forceinline__ int coverage(const Tables *__restrict__ t, int lane, U twice, U occupied,
                                        int threshold) {
    U eligible = (lane < 16 ? ~twice : 0u);
    if (lane == 15)
        eligible &= 0x00ffffffu;
    U todo = __ballot_sync(allLanes, eligible != 0);
    U outside = 0;
    int seen = 0;
    while (todo) {
        const int word = __ffs(todo) - 1;
        todo &= todo - 1;
        U v = broadcast(eligible, word);
        while (v) {
            int g = 32 * word + __ffs(v) - 1;
            v &= v - 1;
            U add = lane < 23 ? t->support[g][lane] : 0;
            outside |= add;
            // Only non-endpoint checks may stop at the pruning threshold.
            if (early && !threshold && ++seen == 16) {
                if (countBits(outside, occupied) >= 203)
                    return 203;
                seen = 0;
            }
        }
    }
    return countBits(outside, occupied);
}

template <bool early>
__device__ __forceinline__ void expand(const State *__restrict__ from, State *__restrict__ next,
                                       const Tables *__restrict__ t, Step *__restrict__ out,
                                       Wide *__restrict__ passing, int lane) {
    U used = lane < 24 ? from->used[lane] : 0u;
    U m = broadcast(used, 23), tailWord = broadcast(used, 22);
    int r = depth(m) + 1;
    int s = score(m), p = peak(m);
    const int cut = limitAt(cfg, r, p);
    if (s + 5 < cut)
        return;
    U move = t->move[lastRow(tailWord)][lane]; // low 10 bits are the candidate colour
    const int col = move & 1023;
    const int join = lane / 6, len = lane % 6 + 1;
    U busy = broadcast(used, col >> 5);
    U conflicts = __ballot_sync(allLanes, (busy >> (col & 31)) & 1u);
    const U prefix = ((1u << len) - 1u) << (join * 6);
    U choices = __ballot_sync(allLanes, lane < 30 && !(conflicts & prefix) && s + 8 * len - 43 >= cut);
    if (!choices)
        return;
    const U one = lane < 16 ? from->once[lane] : 0u;
    const U two = lane < 16 ? from->twice[lane] : 0u;
    if (lane == 22)
        used &= maskLast;
    if (lane == 23)
        used = 0;
    const int k = ordinal(m, tailWord);
    while (choices) {
        int j = __ffs(choices) - 1;
        choices &= choices - 1;
        int l = j % 6 + 1, q = s + 8 * l - 43;
        const State &delta = t->change[broadcast(move, j) >> 10];
        U a = lane < 24 ? delta.used[lane] : 0u;
        U b = lane < 16 ? delta.once[lane] : 0u;
        U c = lane < 16 ? delta.twice[lane] : 0u;
        U u = used | a;
        U t2 = two | c | (one & b);
        int need = needAt(cfg, r, q);
        if (need || (r >= 40 && r % 6 == 0)) {
            int n = coverage<early>(t, lane, t2, u, need);
            if (lane == 0 && need) {
                atomicAdd(&out->hits, 1u);
                atomicMax(&out->peak, U(n));
                if (n >= need) {
                    atomicAdd(&out->pass, 1u);
                    atomicAdd(passing + k, 1ull);
                }
            }
            if (n < 203) {
                if (!lane)
                    atomicAdd(&out->cut, 1u);
                // In the CPU loop the break also removes every longer length
                // of this join. Do not touch the other joins of this parent.
                choices &= ~(63u << ((j / 6) * 6));
                continue;
            }
        }
        int h = q >= cfg.later[r] ? 1000 : (p > q ? p : q);
        U ticket = 0;
        if (!lane)
            ticket = atomicAdd(&out->active, 1u);
        State &dest = next[broadcast(ticket, 0)];
        if (lane == 22)
            u |= (tailWord & 0xe0000000U);
        if (lane == 23)
            u = meta(r, holes(m) + 6 - l, h, k);
        if (lane < 24)
            dest.used[lane] = u;
        if (lane < 16) {
            dest.once[lane] = one | b;
            dest.twice[lane] = t2;
        }
    }
}

// The uniforms in 'previous' belong to the previous kernel in this stream.
// Spare parents are spilled in LIFO order. A step reads the spill OR writes
// it, never both. The next buffer always holds 30*width children even in
// the worst case. No speculative batch may discard or double-count a child.
template <bool early>
__global__ void advance(const State *__restrict__ current, State *__restrict__ next,
                        State *__restrict__ stack, const Tables *__restrict__ t,
                        Wide *__restrict__ passing, const Step *__restrict__ previous,
                        Step *__restrict__ out, int width, int capacity) {
    int z = blockIdx.x * blockDim.x + threadIdx.x, lane = threadIdx.x & 31;
    int stride = blockDim.x * gridDim.x;
    int n = int(previous->active), top = int(previous->stack);
    if (previous->fail || n + top > capacity || n > 30 * width) {
        if (!z)
            out->fail = 1;
        return;
    }
    if (n + top == 0)
        return;
    int take = takeCount(n + top, width, capacity);
    if (!z)
        out->stack = n + top - take;
    if (n > take) {
        const U *a = reinterpret_cast<const U *>(current);
        U *b = reinterpret_cast<U *>(stack + top);
        // Copy earlier parents, expanding the newest first.
        for (int i = z; i < (n - take) * 56; i += stride)
            b[i] = a[i];
    }
    for (int w = z / 32; w < take; w += stride / 32) {
        int ix = n - 1 - w;
        const State *parent = ix >= 0 ? current + ix : stack + (top + ix);
        expand<early>(parent, next, t, out, passing, lane);
    }
}

class Runner final : public Device {
    State *in = nullptr, *out = nullptr, *stack = nullptr;
    Tables *tables = nullptr;
    Wide *passing = nullptr;
    Step *report = nullptr, *host = nullptr;
    cudaStream_t stream = nullptr;
    cudaGraph_t graph = nullptr;
    cudaGraphExec_t exec = nullptr;
    int width, capacity, rounds;
    using Clock = std::chrono::steady_clock;
    void sync() { CUDA_OK(cudaStreamSynchronize(stream)); }

  public:
    Runner(const Rules &q, const Tables &tb, int w, int cap, int repeat, int variant)
        : width(w), capacity(cap), rounds(repeat) {
        if (w < 1024 || w > 131072 || cap < 30 * w + 30 * levels || cap > 8000000 || repeat < 2 ||
            repeat % 2 || repeat > 256)
            throw std::runtime_error("Invalid GPU configuration");
        CUDA_OK(cudaSetDeviceFlags(cudaDeviceScheduleBlockingSync));
        CUDA_OK(cudaSetDevice(0));
        cudaDeviceProp prop{};
        CUDA_OK(cudaGetDeviceProperties(&prop, 0));
        if (prop.warpSize != 32)
            throw std::runtime_error("Warp width must be 32");
        size_t freeBytes, totalBytes;
        CUDA_OK(cudaMemGetInfo(&freeBytes, &totalBytes));
        const size_t bytes = size_t(60 * w + cap) * sizeof(State) + sizeof(Tables);
        std::cout << "Device 0 " << prop.name << " cc " << prop.major << '.' << prop.minor
                  << " working_MiB " << (bytes >> 20) << " width " << w << " capacity " << cap
                  << " burst " << repeat << " early " << variant << std::endl;
        if (freeBytes < bytes + (size_t(384) << 20))
            throw std::runtime_error("Insufficient free GPU memory");
        CUDA_OK(cudaStreamCreateWithFlags(&stream, cudaStreamNonBlocking));
        CUDA_OK(cudaMalloc(&in, size_t(30 * w) * sizeof(State)));
        CUDA_OK(cudaMalloc(&out, size_t(30 * w) * sizeof(State)));
        CUDA_OK(cudaMalloc(&stack, size_t(cap) * sizeof(State)));
        CUDA_OK(cudaMalloc(&tables, sizeof(Tables)));
        CUDA_OK(cudaMalloc(&report, (rounds + 1) * sizeof(Step)));
        CUDA_OK(cudaMalloc(&passing, roots * sizeof(Wide)));
        CUDA_OK(cudaMallocHost(&host, rounds * sizeof(Step)));
        CUDA_OK(cudaMemcpy(tables, &tb, sizeof(Tables), cudaMemcpyHostToDevice));
        CUDA_OK(cudaMemcpyToSymbol(cfg, &q, sizeof(Rules)));
        CUDA_OK(cudaDeviceSynchronize());
        int grid = prop.multiProcessorCount * 8;
        CUDA_OK(cudaStreamBeginCapture(stream, cudaStreamCaptureModeThreadLocal));
        CUDA_OK(cudaMemsetAsync(report + 1, 0, rounds * sizeof(Step), stream));
        for (int i = 0; i < rounds; i++) {
            State *a = i % 2 ? out : in;
            State *b = i % 2 ? in : out;
            if (variant)
                advance<true><<<grid, 128, 0, stream>>>(a, b, stack, tables, passing, report + i,
                                                        report + i + 1, width, capacity);
            else
                advance<false><<<grid, 128, 0, stream>>>(a, b, stack, tables, passing, report + i,
                                                         report + i + 1, width, capacity);
            CUDA_OK(cudaGetLastError());
        }
        CUDA_OK(
            cudaMemcpyAsync(host, report + 1, rounds * sizeof(Step), cudaMemcpyDeviceToHost, stream));
        CUDA_OK(
            cudaMemcpyAsync(report, report + rounds, sizeof(Step), cudaMemcpyDeviceToDevice, stream));
        CUDA_OK(cudaStreamEndCapture(stream, &graph));
        CUDA_OK(cudaGraphInstantiate(&exec, graph, 0ull));
    }
    void solve(Queue &queue, Check check, bool testPause) override {
        Result &acc = queue.sums;
        if (queue.active.size() > size_t(30 * width) ||
            queue.stack.size() + queue.active.size() > size_t(capacity))
            throw std::runtime_error("Queue does not fit GPU parameters");
        Step seed{U(queue.active.size()), U(queue.stack.size()), 0, 0, 0, 0, 0, 0};
        if (!seed.active && !seed.stack)
            return;
        if (seed.active)
            CUDA_OK(cudaMemcpy(in, queue.active.data(), seed.active * sizeof(State),
                               cudaMemcpyHostToDevice));
        if (seed.stack)
            CUDA_OK(cudaMemcpy(stack, queue.stack.data(), seed.stack * sizeof(State),
                               cudaMemcpyHostToDevice));
        CUDA_OK(cudaMemcpy(passing, acc.byRoot, sizeof(acc.byRoot), cudaMemcpyHostToDevice));
        CUDA_OK(cudaMemcpy(report, &seed, sizeof(seed), cudaMemcpyHostToDevice));
        CUDA_OK(cudaDeviceSynchronize());
        auto begin = Clock::now(), last = begin;
        Wide prior = acc.nodes;
        for (;;) {
            CUDA_OK(cudaGraphLaunch(exec, stream));
            sync();
            for (int j = 0; j < rounds; j++) {
                Step x = host[j];
                U n = seed.active + seed.stack;
                int take = takeCount(int(n), width, capacity);
                if (x.fail || x.active + x.stack > U(capacity) || x.stack != n - U(take) ||
                    x.active + x.cut > U(30 * take) || x.hits > x.active + x.cut || x.pass > x.hits ||
                    x.peak > 720)
                    throw std::runtime_error("Invalid device step or capacity exhausted");
                if (n)
                    acc.rounds++;
                acc.high = std::max(acc.high, x.active + x.stack);
                acc.nodes += x.active + x.cut;
                acc.cuts += x.cut;
                acc.hits += x.hits;
                acc.pass += x.pass;
                acc.peak = std::max(acc.peak, x.peak);
                seed = x;
            }
            bool done = !seed.active && !seed.stack;
            auto at = Clock::now();
            if (at - last > std::chrono::seconds(15)) {
                double seconds = std::chrono::duration<double>(at - begin).count();
                std::cout << "search " << acc.nodes << " pending " << seed.active + seed.stack
                          << " hits " << acc.hits << " pass " << acc.pass << " M/s "
                          << (acc.nodes - prior) / seconds / 1e6 << std::endl;
                last = at;
            }
            if (done || testPause || check()) {
                acc.gpuSeconds += std::chrono::duration<double>(at - begin).count();
                CUDA_OK(cudaMemcpy(acc.byRoot, passing, sizeof(acc.byRoot), cudaMemcpyDeviceToHost));
                queue.active.resize(seed.active);
                queue.stack.resize(seed.stack);
                if (seed.active)
                    CUDA_OK(cudaMemcpy(queue.active.data(), in, seed.active * sizeof(State),
                                       cudaMemcpyDeviceToHost));
                if (seed.stack)
                    CUDA_OK(cudaMemcpy(queue.stack.data(), stack, seed.stack * sizeof(State),
                                       cudaMemcpyDeviceToHost));
                if (!done)
                    throw Interrupt{};
                break;
            }
        }
    }
    ~Runner() {
        cudaGraphExecDestroy(exec);
        cudaGraphDestroy(graph);
        cudaFreeHost(host);
        cudaFree(report);
        cudaFree(passing);
        cudaFree(tables);
        cudaFree(stack);
        cudaFree(in);
        cudaFree(out);
        cudaStreamDestroy(stream);
    }
};
Device *openDevice(const Rules &q, const Tables &tb, int width, int cap, int repeat, int variant) {
    return new Runner(q, tb, width, cap, repeat, variant);
}
} // namespace s8
