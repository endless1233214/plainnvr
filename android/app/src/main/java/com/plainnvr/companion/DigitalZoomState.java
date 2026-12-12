package com.plainnvr.companion;

/** Local viewer transform only; it never issues camera PTZ commands. */
final class DigitalZoomState {
    static final float MAX_SCALE = 4f;
    private float scale = 1f;
    private float x;
    private float y;

    float scale() { return scale; }
    float x() { return x; }
    float y() { return y; }

    void zoom(float factor, float focusX, float focusY, int width, int height) {
        if (width <= 0 || height <= 0 || !Float.isFinite(factor) || factor <= 0) return;
        float next = Math.max(1f, Math.min(MAX_SCALE, scale * factor));
        float ratio = next / scale;
        x = x * ratio + (1f - ratio) * (focusX - width / 2f);
        y = y * ratio + (1f - ratio) * (focusY - height / 2f);
        scale = next;
        clamp(width, height);
    }

    void drag(float dx, float dy, int width, int height) {
        if (scale <= 1f || width <= 0 || height <= 0) return;
        x += dx;
        y += dy;
        clamp(width, height);
    }

    void reset() { scale = 1f; x = 0; y = 0; }

    void clamp(int width, int height) {
        float limitX = (scale - 1f) * width / 2f;
        float limitY = (scale - 1f) * height / 2f;
        x = Math.max(-limitX, Math.min(limitX, x));
        y = Math.max(-limitY, Math.min(limitY, y));
    }
}
