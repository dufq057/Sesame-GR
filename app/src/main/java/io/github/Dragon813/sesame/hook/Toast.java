package io.github.Dragon813.sesame.hook;

import android.content.Context;
import android.os.Handler;
import android.os.Looper;

import io.github.Dragon813.sesame.data.ViewAppInfo;
import io.github.Dragon813.sesame.model.normal.base.BaseModel;
import io.github.Dragon813.sesame.util.Log;

public class Toast {
    private static final String TAG = Toast.class.getSimpleName();

    public static void show(CharSequence cs) {
        show(cs, false);
    }

    public static void show(CharSequence cs, boolean force) {
        Context context;
        try {
            context = ApplicationHook.getContext();
        } catch (Throwable t) {
            // 模块配置 UI 进程没有 Xposed 环境, ApplicationHook 类无法链接, 回退到应用上下文
            context = null;
        }
        if (context != null) {
            if (force || BaseModel.getShowToast().getValue()) {
                show(context, ApplicationHook.getMainHandler(), cs);
            }
            return;
        }
        Context app = ViewAppInfo.getContext();
        if (app != null) {
            show(app, new Handler(Looper.getMainLooper()), cs);
        }
    }

    public static void show(Context context, Handler handler, CharSequence cs) {
        try {
            handler.post(() -> {
                try {
                    android.widget.Toast toast = android.widget.Toast.makeText(context, cs, android.widget.Toast.LENGTH_SHORT);
                    toast.setGravity(toast.getGravity(), toast.getXOffset(), BaseModel.getToastOffsetY().getValue());
                    toast.show();
                } catch (Throwable t) {
                    Log.error(TAG, "show.run err:");
                    Log.printStackTrace(TAG, t);
                }
            });
        } catch (Throwable t) {
            Log.error(TAG, "show err:");
            Log.printStackTrace(TAG, t);
        }
    }
}
