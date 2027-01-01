package com.plainnvr.companion;

import android.app.Activity;
import android.graphics.Matrix;
import android.view.GestureDetector;
import android.view.MotionEvent;
import android.view.TextureView;

import androidx.media3.ui.PlayerView;

/** Gestures transform the existing player's video surface without contacting the camera. */
final class LiveZoomController {
    private final DigitalZoomState state = new DigitalZoomState();
    private final TextureView surface;
    private boolean pinching;
    private float previousSpan;

    LiveZoomController(Activity activity, PlayerView playerView) {
        if (!(playerView.getVideoSurfaceView() instanceof TextureView))
            throw new IllegalStateException("Live player must use a TextureView");
        surface = (TextureView) playerView.getVideoSurfaceView();
        GestureDetector gestures = new GestureDetector(activity,
                new GestureDetector.SimpleOnGestureListener() {
                    @Override public boolean onDown(MotionEvent event) { return true; }
                    @Override public boolean onScroll(MotionEvent first, MotionEvent current,
                                                      float distanceX, float distanceY) {
                        if (pinching) return false;
                        state.drag(-distanceX, -distanceY, surface.getWidth(), surface.getHeight());
                        apply();
                        return true;
                    }
                    @Override public boolean onDoubleTap(MotionEvent event) {
                        state.reset();
                        apply();
                        return true;
                    }
                });
        surface.setOnTouchListener((view, event) -> {
            int action = event.getActionMasked();
            if (action == MotionEvent.ACTION_POINTER_DOWN && event.getPointerCount() >= 2) {
                previousSpan = span(event);
                pinching = previousSpan > 0;
            } else if (action == MotionEvent.ACTION_MOVE && pinching && event.getPointerCount() >= 2) {
                float currentSpan = span(event);
                if (currentSpan > 0 && previousSpan > 0) {
                    state.zoom(currentSpan / previousSpan,
                            (event.getX(0) + event.getX(1)) / 2f,
                            (event.getY(0) + event.getY(1)) / 2f,
                            surface.getWidth(), surface.getHeight());
                    apply();
                }
                previousSpan = currentSpan;
            } else if (action == MotionEvent.ACTION_POINTER_UP || action == MotionEvent.ACTION_CANCEL
                    || action == MotionEvent.ACTION_UP) {
                pinching = false;
                previousSpan = 0;
            }
            if (!pinching && event.getPointerCount() == 1) gestures.onTouchEvent(event);
            return true;
        });
        surface.addOnLayoutChangeListener((view, left, top, right, bottom,
                                           oldLeft, oldTop, oldRight, oldBottom) -> apply());
    }

    private static float span(MotionEvent event) {
        return (float) Math.hypot(event.getX(1) - event.getX(0),
                event.getY(1) - event.getY(0));
    }

    private void apply() {
        int width = surface.getWidth();
        int height = surface.getHeight();
        if (width <= 0 || height <= 0) return;
        state.clamp(width, height);
        Matrix matrix = new Matrix();
        matrix.setScale(state.scale(), state.scale(), width / 2f, height / 2f);
        matrix.postTranslate(state.x(), state.y());
        surface.setTransform(matrix);
        surface.invalidate();
    }
}
