extern long syscall(long, ...);
extern unsigned long getauxval(unsigned long);
int probe_run(void) {
    unsigned char bytes[16];
    /* Functional API check only; this does not assess entropy quality. */
    if (syscall(278L, bytes, 16L, 0L, 0L, 0L, 0L) != 16) return 1;
    unsigned long p = getauxval(25);
    if (!p || p != getauxval(25)) return 2;
    return 0;
}
