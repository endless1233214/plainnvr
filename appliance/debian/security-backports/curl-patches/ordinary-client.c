/* Ordinary valid-data compatibility checks. No malformed/security fixtures. */
#include <curl/curl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct response { char bytes[4096]; size_t used; };
static void fail(const char *label) { fprintf(stderr,"FAIL %s\n",label); exit(1); }
static size_t write_body(char *p,size_t size,size_t n,void *user) {
  struct response *r=user; size_t bytes=size*n;
  if(bytes>sizeof(r->bytes)-1-r->used)return 0;
  memcpy(r->bytes+r->used,p,bytes);r->used+=bytes;r->bytes[r->used]=0;return bytes;
}
#define OPT(h,o,v) do { if(curl_easy_setopt(h,o,v)!=CURLE_OK)fail(#o); } while(0)
static CURL *new_handle(struct response *r) {
  CURL *h=curl_easy_init();if(!h)fail("easy init");
  OPT(h,CURLOPT_WRITEFUNCTION,write_body);OPT(h,CURLOPT_WRITEDATA,r);
  OPT(h,CURLOPT_TIMEOUT,10L);OPT(h,CURLOPT_NOPROXY,"*");return h;
}
static void request(CURL *h,struct response *r,const char *url,const char *body,const char *label) {
  r->used=0;r->bytes[0]=0;OPT(h,CURLOPT_URL,url);
  if(curl_easy_perform(h)!=CURLE_OK)fail(label);
  if(strcmp(r->bytes,body))fail(label);
  printf("PASS %s\n",label);
}
static void path(char *out,size_t n,const char *base,const char *suffix) {
  if(snprintf(out,n,"%s%s",base,suffix)<0)fail("path");
}
int main(int argc,char **argv) {
  if(argc!=6)return 2;
  if(curl_global_init(CURL_GLOBAL_DEFAULT)!=CURLE_OK)fail("global init");
  char url[1024],ca[1024],cert[1024],key[1024],netrc[1024];
  struct response r={0};CURL *h=new_handle(&r);
  CURLU *u=curl_url();char *host=0;
  if(!u||curl_url_set(u,CURLUPART_URL,"https://localhost/ordinary",0)||curl_url_get(u,CURLUPART_HOST,&host,0))fail("URL API");
  if(strcmp(host,"localhost"))fail("URL host");
  curl_free(host);curl_url_cleanup(u);puts("PASS URL API");
  path(url,sizeof(url),argv[1],"/plain");request(h,&r,url,"ordinary fixture\n","HTTP GET");
  path(url,sizeof(url),argv[1],"/redirect");OPT(h,CURLOPT_FOLLOWLOCATION,1L);
  request(h,&r,url,"ordinary fixture\n","ordinary redirect");
  char *effective=0;if(curl_easy_getinfo(h,CURLINFO_EFFECTIVE_URL,&effective)||!strstr(effective,"/plain"))fail("effective URL");puts("PASS effective URL");
  path(url,sizeof(url),argv[1],"/range");OPT(h,CURLOPT_RANGE,"0-3");request(h,&r,url,"0123","range GET");OPT(h,CURLOPT_RANGE,NULL);
  path(url,sizeof(url),argv[1],"/echo");OPT(h,CURLOPT_POSTFIELDS,"ordinary=fixture");request(h,&r,url,"ordinary=fixture","ordinary POST");
  OPT(h,CURLOPT_HTTPGET,1L);path(url,sizeof(url),argv[1],"/plain");request(h,&r,url,"ordinary fixture\n","reused handle GET");
  CURL *copy=curl_easy_duphandle(h);if(!copy)fail("duplicate");request(copy,&r,url,"ordinary fixture\n","duplicate handle GET");curl_easy_cleanup(copy);
  path(netrc,sizeof(netrc),argv[4],"/netrc");OPT(h,CURLOPT_NETRC_FILE,netrc);OPT(h,CURLOPT_NETRC,(long)CURL_NETRC_REQUIRED);
  path(url,sizeof(url),argv[1],"/auth");request(h,&r,url,"matching identity\n","ordinary matching netrc");curl_easy_cleanup(h);
  h=new_handle(&r);path(ca,sizeof(ca),argv[4],"/ca.pem");OPT(h,CURLOPT_CAINFO,ca);
  path(url,sizeof(url),argv[2],"/plain");request(h,&r,url,"ordinary fixture\n","HTTPS verified localhost");
  request(h,&r,url,"ordinary fixture\n","HTTPS reused handle");curl_easy_cleanup(h);
  h=new_handle(&r);OPT(h,CURLOPT_CAINFO,ca);OPT(h,CURLOPT_PROXY,argv[5]);OPT(h,CURLOPT_NOPROXY,"");OPT(h,CURLOPT_HTTPPROXYTUNNEL,1L);
  path(url,sizeof(url),argv[2],"/plain");request(h,&r,url,"ordinary fixture\n","HTTPS through ordinary CONNECT proxy");curl_easy_cleanup(h);
  h=new_handle(&r);OPT(h,CURLOPT_CAINFO,ca);
  path(cert,sizeof(cert),argv[4],"/client-one.pem");path(key,sizeof(key),argv[4],"/client-one.key");
  OPT(h,CURLOPT_SSLCERT,cert);OPT(h,CURLOPT_SSLKEY,key);OPT(h,CURLOPT_SSLCERTTYPE,"PEM");OPT(h,CURLOPT_SSLKEYTYPE,"PEM");
  path(url,sizeof(url),argv[3],"/identity");request(h,&r,url,"fixture-one\n","ordinary mutual TLS first identity");
  path(cert,sizeof(cert),argv[4],"/client-two.pem");path(key,sizeof(key),argv[4],"/client-two.key");
  OPT(h,CURLOPT_SSLCERT,cert);OPT(h,CURLOPT_SSLKEY,key);
  request(h,&r,url,"fixture-two\n","ordinary mutual TLS changed identity");
  copy=curl_easy_duphandle(h);if(!copy)fail("TLS duplicate");request(copy,&r,url,"fixture-two\n","mutual TLS duplicate config");curl_easy_cleanup(copy);curl_easy_cleanup(h);
  h=new_handle(&r);snprintf(url,sizeof(url),"file://%s/ordinary.txt",argv[4]);request(h,&r,url,"ordinary local file\n","file transfer");curl_easy_cleanup(h);
  curl_global_cleanup();puts("ORDINARY_CURL_COMPATIBILITY_PASS");return 0;
}
