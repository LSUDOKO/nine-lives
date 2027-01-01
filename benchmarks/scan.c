// One comparison per guest page. ctypes releases the GIL during this call.
// Partition by page index so a split never duplicates or skips a page.
#include <stddef.h>
int scan(const unsigned char *area, const unsigned char *expected,
         size_t begin, size_t end) {
    unsigned int mismatch = 0;
    for (size_t i = begin; i < end; ++i)
        mismatch |= area[i * 4096] ^ expected[i];
    return mismatch == 0;
}
