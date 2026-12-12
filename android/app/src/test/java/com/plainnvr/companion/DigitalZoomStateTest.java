package com.plainnvr.companion;

import org.junit.Test;

import static org.junit.Assert.assertEquals;

public final class DigitalZoomStateTest {
    @Test public void defaultsToLocalDigitalZoomAndResets() {
        DigitalZoomState zoom = new DigitalZoomState();
        assertEquals(1f, zoom.scale(), 0f);
        zoom.zoom(2f, 100f, 100f, 200, 200);
        zoom.drag(20f, -30f, 200, 200);
        assertEquals(2f, zoom.scale(), 0f);
        assertEquals(20f, zoom.x(), 0f);
        assertEquals(-30f, zoom.y(), 0f);
        zoom.reset();
        assertEquals(1f, zoom.scale(), 0f);
        assertEquals(0f, zoom.x(), 0f);
        assertEquals(0f, zoom.y(), 0f);
    }

    @Test public void clampsScaleAndPanForEitherOrientation() {
        DigitalZoomState zoom = new DigitalZoomState();
        zoom.zoom(50f, 150f, 50f, 300, 100);
        assertEquals(4f, zoom.scale(), 0f);
        zoom.drag(10000f, -10000f, 300, 100);
        assertEquals(450f, zoom.x(), 0f);
        assertEquals(-150f, zoom.y(), 0f);
        zoom.clamp(100, 300);
        assertEquals(150f, zoom.x(), 0f);
        assertEquals(-150f, zoom.y(), 0f);
        zoom.zoom(.001f, 50f, 150f, 100, 300);
        assertEquals(1f, zoom.scale(), 0f);
        assertEquals(0f, zoom.x(), 0f);
        assertEquals(0f, zoom.y(), 0f);
    }
}
