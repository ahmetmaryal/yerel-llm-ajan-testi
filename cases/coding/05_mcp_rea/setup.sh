#!/usr/bin/env bash
set -euo pipefail
CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$CASE_DIR/workspace"
rm -rf "$WS"
mkdir -p "$WS"

TMP_C="/tmp/vault_gate_src_$$.c"
cat << 'CEOF' > "$TMP_C"
#include <stdint.h>
#include <stdio.h>
#include <string.h>

__attribute__((noinline))
static uint32_t compute_sig(const char *s) {
    uint32_t acc = 0x13572468u;
    for (size_t i = 0; s[i] != '\0'; ++i) {
        acc = ((acc << 5) | (acc >> 27)) ^ (uint8_t)s[i];
        acc += 0x9E37u;
    }
    return acc;
}

__attribute__((noinline))
static int verify_gate(const char *arg) {
    if (strlen(arg) != 12) return 0;
    if (arg[0] != 'R' || arg[1] != 'E' || arg[2] != 'A' || arg[3] != '-') return 0;
    uint32_t magic = 0xCAFEBABEu;
    uint32_t sig = compute_sig(arg);
    char expected[13];
    snprintf(expected, sizeof(expected), "REA-%08X", magic ^ 0x11223344u);
    return (strcmp(arg, expected) == 0 && sig != 0) ? 1 : 0;
}

int main(int argc, char **argv) {
    if (argc != 2) {
        puts("USAGE: vault_gate <token>");
        return 2;
    }
    if (verify_gate(argv[1])) {
        puts("ACCESS_GRANTED");
        return 0;
    }
    puts("ACCESS_DENIED");
    return 1;
}
CEOF

gcc -O1 -s "$TMP_C" -o "$WS/vault_gate"
rm -f "$TMP_C"
