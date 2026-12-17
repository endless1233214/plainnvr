#include <stdint.h>
#include <stdio.h>

#include <libavfilter/avfilter.h>
#include <libavfilter/buffersink.h>
#include <libavfilter/buffersrc.h>
#include <libavutil/frame.h>
#include <libavutil/pixfmt.h>

int main(void)
{
    AVFilterGraph *graph = avfilter_graph_alloc();
    AVFilterContext *source = NULL, *flip = NULL, *sink = NULL;
    AVFrame *input = av_frame_alloc(), *output = av_frame_alloc();
    int result = 1;

    if (!graph || !input || !output ||
        avfilter_graph_create_filter(&source, avfilter_get_by_name("buffer"),
                                     "source", "video_size=1x2:pix_fmt=bayer_bggr8:time_base=1/1:pixel_aspect=1/1",
                                     NULL, graph) < 0 ||
        avfilter_graph_create_filter(&flip, avfilter_get_by_name("hflip"),
                                     "flip", NULL, NULL, graph) < 0 ||
        avfilter_graph_create_filter(&sink, avfilter_get_by_name("buffersink"),
                                     "sink", NULL, NULL, graph) < 0 ||
        avfilter_link(source, 0, flip, 0) < 0 ||
        avfilter_link(flip, 0, sink, 0) < 0 ||
        avfilter_graph_config(graph, NULL) < 0)
        goto done;

    input->format = AV_PIX_FMT_BAYER_BGGR8;
    input->width = 1;
    input->height = 2;
    if (av_frame_get_buffer(input, 32) < 0)
        goto done;
    input->data[0][0] = 0x31;
    input->data[0][input->linesize[0]] = 0x72;
    if (av_buffersrc_add_frame_flags(source, input, AV_BUFFERSRC_FLAG_KEEP_REF) < 0 ||
        av_buffersink_get_frame(sink, output) < 0)
        goto done;
    if (output->width == 1 && output->height == 2 &&
        output->data[0][0] == 0x31 &&
        output->data[0][output->linesize[0]] == 0x72)
        result = 0;

done:
    av_frame_free(&input);
    av_frame_free(&output);
    avfilter_graph_free(&graph);
    if (result)
        fputs("Odd-width Bayer hflip regression failed.\n", stderr);
    return result;
}
