/* Ordinary valid configuration checks only. No physical ALSA device is opened. */
#include <alsa/asoundlib.h>
#include <stdio.h>
#include <string.h>

int main(void) {
 const char *names[] = {"fixture_null", "fixture_route", "fixture_sparse"};
 for (unsigned i=0;i<3;i++) {
  snd_pcm_t *pcm=NULL;
  int err=snd_pcm_open(&pcm,names[i],SND_PCM_STREAM_PLAYBACK,0);
  if(err<0){fprintf(stderr,"Open %s failed: %s\n",names[i],snd_strerror(err));return 1;}
  if(i<2){
   err=snd_pcm_set_params(pcm,SND_PCM_FORMAT_S16_LE,SND_PCM_ACCESS_RW_INTERLEAVED,2,48000,0,50000);
   if(err<0){fprintf(stderr,"Parameters %s failed: %s\n",names[i],snd_strerror(err));snd_pcm_close(pcm);return 1;}
   short frames[16]={0};
   if(snd_pcm_writei(pcm,frames,8)!=8){fprintf(stderr,"Null output failed\n");snd_pcm_close(pcm);return 1;}
  }
  if(snd_pcm_close(pcm)<0)return 1;
  printf("PASS %s\n",names[i]);
 }
 snd_ctl_elem_id_t *id=NULL;
 if(snd_ctl_elem_id_malloc(&id)<0)return 1;
 const char *controls[]={"name='Master Playback Volume',index=0","name=PCM,index=0","numid=1"};
 for(unsigned i=0;i<3;i++){
  snd_ctl_elem_id_clear(id);
  if(snd_ctl_ascii_elem_id_parse(id,controls[i])<0){snd_ctl_elem_id_free(id);return 1;}
 }
 snd_ctl_elem_id_free(id);
 puts("PASS three ordinary control identifiers");
 snd_config_update_free_global();
 return 0;
}
