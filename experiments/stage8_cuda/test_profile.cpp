// Standalone constructor checks. No search, device or checkpoint is needed.
#include "reference.hpp"

int main() {
    // Even a range that fits in the table is not a supported search.
    // B = 17 was the first out-of-bounds write in the old all-five path.
    for (int hi : {0, 17, 30}) {
        try {
            Profile unsupported(0, 10, 0, 0, 0, 0, hi);
        } catch (const std::invalid_argument &) {
            continue;
        }
        std::cerr << "Accepted a non-mixed profile with hi = " << hi << '\n';
        return 1;
    }
    const Profile fixed(0, 8, 1, 0, 0, 0, 24);
    require(fixed.altCount == 591 && fixed.maxR == 96);
    std::cout << "Profile checks passed\n";
}
