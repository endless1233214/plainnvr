package com.plainnvr.companion;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;

import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;

import org.junit.Test;
import org.junit.runner.RunWith;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

@RunWith(AndroidJUnit4.class)
public final class StartupDeviceTest {
    @Test public void freshLaunchIsInteractiveAndCancelClosesDelayedConnection() throws Exception {
        Context context = InstrumentationRegistry.getInstrumentation().getTargetContext();
        context.getSharedPreferences(MainActivity.class.getName(), Context.MODE_PRIVATE)
                .edit().clear().commit();
        ExecutorService fixture = Executors.newSingleThreadExecutor();
        CountDownLatch accepted = new CountDownLatch(1);
        try (ServerSocket listener = new ServerSocket(0, 1, InetAddress.getByName("127.0.0.1"))) {
            Future<Boolean> disconnected = fixture.submit(() -> {
                try (Socket socket = listener.accept()) {
                    socket.setSoTimeout(4000);
                    BufferedReader input = new BufferedReader(new InputStreamReader(
                            socket.getInputStream(), StandardCharsets.UTF_8));
                    while (true) {
                        String line = input.readLine();
                        if (line == null || line.isEmpty()) break;
                    }
                    accepted.countDown();
                    return socket.getInputStream().read() == -1;
                }
            });
            Intent intent = new Intent(context, MainActivity.class);
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
            Activity activity = InstrumentationRegistry.getInstrumentation().startActivitySync(intent);
            try {
                InstrumentationRegistry.getInstrumentation().waitForIdleSync();
                EditText address = find(activity.getWindow().getDecorView(), EditText.class, null);
                Button connect = find(activity.getWindow().getDecorView(), Button.class, "Connect");
                Button cancel = find(activity.getWindow().getDecorView(), Button.class, "Cancel connection");
                assertNotNull(address);
                assertNotNull(connect);
                assertNotNull(cancel);
                assertEquals(View.GONE, cancel.getVisibility());
                assertFalse("Fresh launch made an unsolicited request", accepted.await(200, TimeUnit.MILLISECONDS));
                InstrumentationRegistry.getInstrumentation().runOnMainSync(() -> {
                    address.setText("http://127.0.0.1:" + listener.getLocalPort());
                    connect.performClick();
                });
                assertTrue("Explicit request did not reach fixture", accepted.await(2, TimeUnit.SECONDS));
                assertEquals(View.VISIBLE, cancel.getVisibility());
                assertTrue("Form blocked while connecting", address.isEnabled());
                InstrumentationRegistry.getInstrumentation().runOnMainSync(cancel::performClick);
                assertTrue("Cancel did not close delayed request", disconnected.get(2, TimeUnit.SECONDS));
                assertEquals(View.GONE, cancel.getVisibility());
                assertTrue(address.isEnabled());
            } finally {
                InstrumentationRegistry.getInstrumentation().runOnMainSync(activity::finish);
            }
        } finally {
            fixture.shutdownNow();
        }
    }

    private static <T extends View> T find(View root, Class<T> kind, String text) {
        if (kind.isInstance(root) && (text == null ||
                (root instanceof Button && text.contentEquals(((Button) root).getText()))))
            return kind.cast(root);
        if (root instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) root;
            for (int index = 0; index < group.getChildCount(); index++) {
                T found = find(group.getChildAt(index), kind, text);
                if (found != null) return found;
            }
        }
        return null;
    }
}
