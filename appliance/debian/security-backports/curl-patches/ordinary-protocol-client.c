/* Ordinary successful FTP/TFTP transfers against loopback fixtures only. */
#include <curl/curl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static const char body[]="ordinary protocol fixture\n";
struct state {char output[256];size_t used,sent;};
static size_t receive(char*p,size_t a,size_t b,void*u){struct state*s=u;size_t n=a*b;if(n>=sizeof(s->output)-s->used)return 0;memcpy(s->output+s->used,p,n);s->used+=n;s->output[s->used]=0;return n;}
static size_t provide(char*p,size_t a,size_t b,void*u){struct state*s=u;size_t n=sizeof(body)-1-s->sent;if(n>a*b)n=a*b;memcpy(p,body+s->sent,n);s->sent+=n;return n;}
#define SET(o,v) do{if(curl_easy_setopt(h,o,v))return 3;}while(0)
int main(int argc,char**argv){if(argc!=3)return 2;curl_global_init(CURL_GLOBAL_DEFAULT);
 for(int protocol=1;protocol<=2;protocol++)for(int upload=0;upload<2;upload++){
  CURL*h=curl_easy_init();struct state s={0};SET(CURLOPT_URL,argv[protocol]);SET(CURLOPT_TIMEOUT,10L);SET(CURLOPT_NOPROXY,"*");SET(CURLOPT_WRITEFUNCTION,receive);SET(CURLOPT_WRITEDATA,&s);
  if(upload){SET(CURLOPT_UPLOAD,1L);SET(CURLOPT_READFUNCTION,provide);SET(CURLOPT_READDATA,&s);SET(CURLOPT_INFILESIZE_LARGE,(curl_off_t)(sizeof(body)-1));}
  CURLcode code=curl_easy_perform(h);curl_easy_cleanup(h);if(code||(!upload&&strcmp(s.output,body))){fprintf(stderr,"FAIL protocol %d upload %d code %d\n",protocol,upload,code);return 1;}
  printf("PASS ordinary %s %s\n",protocol==1?"FTP":"TFTP",upload?"upload":"download");
 }curl_global_cleanup();return 0;}
