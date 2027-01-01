#!/bin/sh
set -eu
# Compile the real patched function with a minimal model of its context.
# Guard pages catch underflow and overflow on both native architectures;
# AMD64 also uses ASan and UBSan when the Alpine toolchain provides them.
cat > /tmp/mov-bounds.c <<'C'
#include <stdint.h>
#include <stdlib.h>
#include <assert.h>
#include <sys/mman.h>
#include <unistd.h>
#define AV_CODEC_ID_HEVC 173
#define av_assert0 assert
typedef struct { int64_t timestamp; } AVIndexEntry;
typedef struct { AVIndexEntry *index_entries; int nb_index_entries; } FFStream;
typedef struct { int codec_id; } AVCodecParameters;
typedef struct { int sample_offsets_count; int64_t *sample_offsets; int64_t dts_shift; } MOVStreamContext;
typedef struct { void *priv_data; AVCodecParameters *codecpar; FFStream *internal; } AVStream;
static FFStream *ffstream(AVStream *st) { return st->internal; }
static int is_open_key_sample(MOVStreamContext *sc, int sample) { return 0; }
C
awk '/^static int can_seek_to_key_sample\(/ { capture=1 } capture { print } capture && /^}/ { exit }' libavformat/mov.c >> /tmp/mov-bounds.c
cat >> /tmp/mov-bounds.c <<'C'
int main(void) {
  long page_size = sysconf(_SC_PAGESIZE);
  assert(page_size > (long)sizeof(AVIndexEntry));
  char *pages = mmap(NULL, 3 * page_size, PROT_NONE,
                     MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
  assert(pages != MAP_FAILED);
  assert(mprotect(pages + page_size, page_size, PROT_READ | PROT_WRITE) == 0);
  AVIndexEntry *left = (AVIndexEntry *)(pages + page_size);
  AVIndexEntry *right = (AVIndexEntry *)(pages + 2 * page_size - sizeof(*right));
  int64_t *offsets = calloc(2, sizeof(*offsets));
  assert(offsets);
  FFStream internal = { left, 1 };
  MOVStreamContext mov = { 2, offsets, 0 };
  AVCodecParameters codec = { AV_CODEC_ID_HEVC };
  AVStream stream = { &mov, &codec, &internal };
  assert(can_seek_to_key_sample(&stream, -1, 0) == 1);
  internal.index_entries = right;
  assert(can_seek_to_key_sample(&stream, 1, 0) == 1);
  assert(can_seek_to_key_sample(&stream, 2, 0) == 1);
  assert(can_seek_to_key_sample(&stream, 0, 0) == 1);
  assert(munmap(pages, 3 * page_size) == 0);
  free(offsets);
  return 0;
}
C
if [ "$(uname -m)" = x86_64 ]; then
  cc -fsanitize=address,undefined -g /tmp/mov-bounds.c -o /tmp/mov-bounds
else
  cc -g /tmp/mov-bounds.c -o /tmp/mov-bounds
fi
/tmp/mov-bounds
