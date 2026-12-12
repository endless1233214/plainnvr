package com.plainnvr.companion;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.Matrix;
import android.os.SystemClock;
import android.view.MotionEvent;
import android.view.TextureView;

import androidx.media3.ui.PlayerView;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;

import org.junit.Test;
import org.junit.runner.RunWith;

import java.lang.reflect.Field;

import static org.junit.Assert.assertTrue;

@RunWith(AndroidJUnit4.class)
public final class LiveZoomDeviceTest {
    @Test public void pinchTransformsExistingVideoSurfaceWithoutNetwork() throws Exception {
        Context context = InstrumentationRegistry.getInstrumentation().getTargetContext();
        context.getSharedPreferences(MainActivity.class.getName(), Context.MODE_PRIVATE)
                .edit().clear().commit();
        Intent intent = new Intent(context, MainActivity.class);
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
        Activity activity = InstrumentationRegistry.getInstrumentation().startActivitySync(intent);
        try {
            PlayerView[] holder = new PlayerView[1];
            LiveZoomController[] controllers = new LiveZoomController[1];
            InstrumentationRegistry.getInstrumentation().runOnMainSync(() -> {
                PlayerView player = (PlayerView) activity.getLayoutInflater()
                        .inflate(R.layout.live_player, null);
                activity.setContentView(player);
                controllers[0] = new LiveZoomController(activity, player);
                holder[0] = player;
            });
            InstrumentationRegistry.getInstrumentation().waitForIdleSync();
            PlayerView player = holder[0];
            TextureView surface = (TextureView) player.getVideoSurfaceView();
            assertTrue(surface.getWidth() > 0 && surface.getHeight() > 0);
            float centerX = surface.getWidth() / 2f;
            float centerY = surface.getHeight() / 2f;
            long start = SystemClock.uptimeMillis();
            InstrumentationRegistry.getInstrumentation().runOnMainSync(() -> {
                send(surface, start, start, MotionEvent.ACTION_DOWN,
                        centerX - 35, centerY, 0, 0, 1);
                send(surface, start, start + 20,
                        MotionEvent.ACTION_POINTER_DOWN | (1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                        centerX - 35, centerY, centerX + 35, centerY, 2);
                send(surface, start, start + 40, MotionEvent.ACTION_MOVE,
                        centerX - 90, centerY, centerX + 90, centerY, 2);
                send(surface, start, start + 60, MotionEvent.ACTION_MOVE,
                        centerX - 130, centerY, centerX + 130, centerY, 2);
            });
            float[] values = new float[9];
            Matrix matrix = new Matrix();
            surface.getTransform(matrix);
            matrix.getValues(values);
            Field field = LiveZoomController.class.getDeclaredField("state");
            field.setAccessible(true);
            float localScale = ((DigitalZoomState) field.get(controllers[0])).scale();
            assertTrue("Pinch did not scale the Media3 TextureView: scale=" + values[Matrix.MSCALE_X]
                    + " state=" + localScale + " available=" + surface.isAvailable(),
                    values[Matrix.MSCALE_X] > 1.1f);
        } finally {
            InstrumentationRegistry.getInstrumentation().runOnMainSync(activity::finish);
        }
    }

    private static void send(TextureView target, long down, long when, int action,
                             float x0, float y0, float x1, float y1, int pointers) {
        MotionEvent.PointerProperties[] properties = new MotionEvent.PointerProperties[pointers];
        MotionEvent.PointerCoords[] coordinates = new MotionEvent.PointerCoords[pointers];
        for (int index = 0; index < pointers; index++) {
            properties[index] = new MotionEvent.PointerProperties();
            properties[index].id = index;
            properties[index].toolType = MotionEvent.TOOL_TYPE_FINGER;
            coordinates[index] = new MotionEvent.PointerCoords();
            coordinates[index].x = index == 0 ? x0 : x1;
            coordinates[index].y = index == 0 ? y0 : y1;
            coordinates[index].pressure = 1f;
            coordinates[index].size = 1f;
        }
        MotionEvent event = MotionEvent.obtain(down, when, action, pointers, properties,
                coordinates, 0, 0, 1f, 1f, 0, 0, 0, 0);
        target.dispatchTouchEvent(event);
        event.recycle();
    }
}
