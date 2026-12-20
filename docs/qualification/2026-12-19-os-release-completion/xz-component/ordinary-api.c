#include <lzma.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>

int main(void) {
    uint8_t input[16384], packed[32768], decoded[16384];
    const char *line="PlainNVR ordinary configuration and recording metadata fixture.\n";
    for(size_t i=0;i<sizeof(input);++i)input[i]=(uint8_t)line[i%strlen(line)];
    size_t encoded=0, inpos=0, decoded_size=0; uint64_t memlimit=64*1024*1024;
    assert(lzma_easy_buffer_encode(6,LZMA_CHECK_CRC64,NULL,input,sizeof(input),packed,&encoded,sizeof(packed))==LZMA_OK);
    assert(lzma_stream_buffer_decode(&memlimit,0,NULL,packed,&inpos,encoded,decoded,&decoded_size,sizeof(decoded))==LZMA_OK);
    assert(inpos==encoded && decoded_size==sizeof(input) && memcmp(input,decoded,sizeof(input))==0);
    lzma_stream stream=LZMA_STREAM_INIT;
    lzma_mt options={0};options.threads=1;options.block_size=128*1024;options.preset=6;options.check=LZMA_CHECK_CRC64;
    for(int cycle=0;cycle<2;++cycle) {
        /* Ordinary complete-stream reuse with identical options; no interrupted
           reinitialization, changed-size sequence, or malformed input. */
        assert(lzma_stream_encoder_mt(&stream,&options)==LZMA_OK);
        stream.next_in=input;stream.avail_in=sizeof(input);stream.next_out=packed;stream.avail_out=sizeof(packed);
        lzma_ret rc;do {rc=lzma_code(&stream,LZMA_FINISH);}while(rc==LZMA_OK);
        assert(rc==LZMA_STREAM_END && stream.avail_in==0);
        encoded=sizeof(packed)-stream.avail_out;inpos=0;decoded_size=0;memlimit=64*1024*1024;
        assert(lzma_stream_buffer_decode(&memlimit,0,NULL,packed,&inpos,encoded,decoded,&decoded_size,sizeof(decoded))==LZMA_OK);
        assert(decoded_size==sizeof(input) && memcmp(input,decoded,sizeof(input))==0);
    }
    lzma_end(&stream);
    lzma_stream decoder=LZMA_STREAM_INIT;
    assert(lzma_stream_decoder(&decoder,64*1024*1024,0)==LZMA_OK);
    decoder.next_in=packed;decoder.avail_in=encoded;decoder.next_out=decoded;decoder.avail_out=sizeof(decoded);
    assert(lzma_code(&decoder,LZMA_FINISH)==LZMA_STREAM_END);
    assert(decoder.total_out==sizeof(input) && memcmp(input,decoded,sizeof(input))==0);
    lzma_end(&decoder);
    printf("PASS ordinary buffer roundtrip; two completed MT encode lifetimes; stream decode; liblzma=%s\n",lzma_version_string());
    return 0;
}
