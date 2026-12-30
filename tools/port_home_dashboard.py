#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 Home 记账面板移植到新的 Sesame-GR 源码树。

用法:
    python tools/port_home_dashboard.py --source F:/AI/tmp/sesame-v213-work

约定:
- source 必须是上游新版本解压后的源码根目录(含 app/src/main)。
- panel_from 默认是当前仓库根目录, 从中复制面板类/资源; 默认就是最新已移植过的版本。
- 脚本只负责“机械合并”, 每次合并完要 git diff 复核上游新加的界面元素。
"""
import argparse
import shutil
import sys
from pathlib import Path

PANEL_FILES = [
    # UI
    "app/src/main/java/io/github/Dragon813/sesame/ui/home/HomeAccountChart.java",
    "app/src/main/java/io/github/Dragon813/sesame/ui/home/HomeAccountFiles.java",
    "app/src/main/java/io/github/Dragon813/sesame/ui/home/HomeAccountPanel.java",
    "app/src/main/java/io/github/Dragon813/sesame/ui/home/HomeAccountStatistics.java",
    "app/src/main/java/io/github/Dragon813/sesame/ui/home/HomeArtwork.java",
    "app/src/main/java/io/github/Dragon813/sesame/ui/home/HomeDashboardLayout.java",
    "app/src/main/java/io/github/Dragon813/sesame/ui/home/HomeLabels.java",
    "app/src/main/java/io/github/Dragon813/sesame/ui/home/HomeShortcutView.java",
    "app/src/main/java/io/github/Dragon813/sesame/ui/home/HomeStatisticsView.java",
    "app/src/main/java/io/github/Dragon813/sesame/ui/home/HomeToolbar.java",
    # 数据层
    "app/src/main/java/io/github/Dragon813/sesame/util/AccountDailyStatistics.java",
    "app/src/main/java/io/github/Dragon813/sesame/model/task/antMember/MemberPointLedger.java",
    "app/src/main/java/io/github/Dragon813/sesame/model/task/antOrchard/OrchardFertilizerLedger.java",
    # 资源
    "app/src/main/res/layout/activity_main.xml",
    "app/src/main/res/layout/home_orchard_statistics.xml",
    "app/src/main/res/values/home_dashboard.xml",
    "app/src/main/res/values-zh-rCN/home_dashboard.xml",
    "app/src/main/res/drawable-nodpi/home_panel_art.png",
    "app/src/main/res/drawable-nodpi/home_sky_texture.png",
]


class PatchError(RuntimeError):
    pass


def replace_once(path: Path, old: str, new: str, label: str):
    text = path.read_text(encoding="utf-8")
    if new and new in text:
        return  # 已打过
    count = text.count(old)
    if count != 1:
        raise PatchError(f"{path}: [{label}] anchor count={count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def replace_one_of(path: Path, pairs, label: str, required: bool = True):
    """Accept multiple old-anchor variants; skip if any new form already present."""
    text = path.read_text(encoding="utf-8")
    if any(new in text for _, new in pairs):
        return
    matched = [(o, n) for o, n in pairs if text.count(o) == 1]
    if len(matched) != 1:
        if not required:
            return
        raise PatchError(f"{path}: [{label}] anchor variants matched={len(matched)}")
    old, new = matched[0]
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def copy_panel(panel_from: Path, source: Path):
    for rel in PANEL_FILES:
        src = panel_from / rel
        if not src.exists():
            raise PatchError(f"panel source missing: {src}")
        dst = source / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        print("copy:", rel)


def patch_main_activity(source: Path):
    p = source / "app/src/main/java/io/github/Dragon813/sesame/ui/MainActivity.java"
    replace_once(
        p,
        "import io.github.Dragon813.sesame.util.idMap.UserIdMap;\n",
        "import io.github.Dragon813.sesame.util.idMap.UserIdMap;\n"
        "import io.github.Dragon813.sesame.ui.home.HomeAccountStatistics;\n",
        "MainActivity import",
    )
    replace_once(
        p,
        "    private TextView tvStatistics;\n",
        "    private TextView tvStatistics;\n\n"
        "    // 记账面板(移植自 GR 第三方版): 依赖 activity_main 中的 home_orchard_statistics include\n"
        "    private HomeAccountStatistics accountStatistics;\n",
        "MainActivity field",
    )
    replace_once(
        p,
        "        tvStatistics = findViewById(R.id.tv_statistics);\n",
        "        tvStatistics = findViewById(R.id.tv_statistics);\n"
        "        accountStatistics = new HomeAccountStatistics(this);\n",
        "MainActivity onCreate",
    )
    replace_one_of(
        p,
        [
            (
                "                        case \"io.github.Dragon813.sesame.update\":\n"
                "                            Statistics.load();\n"
                "                            tvStatistics.setText(Statistics.getText(MainActivity.this));\n"
                "                            break;\n",
                "                        case \"io.github.Dragon813.sesame.update\":\n"
                "                            Statistics.load();\n"
                "                            tvStatistics.setText(Statistics.getText(MainActivity.this));\n"
                "                            if (hasPermissions) {\n"
                "                                accountStatistics.refresh();\n"
                "                            }\n"
                "                            break;\n",
            ),
            (
                "                        case \"io.github.Dragon813.sesame.update\":\n"
                "                            Statistics.load();\n"
                "                            setStatisticsText();\n"
                "                            break;\n",
                "                        case \"io.github.Dragon813.sesame.update\":\n"
                "                            Statistics.load();\n"
                "                            setStatisticsText();\n"
                "                            if (hasPermissions) {\n"
                "                                accountStatistics.refresh();\n"
                "                            }\n"
                "                            break;\n",
            ),
        ],
        "MainActivity broadcast refresh",
    )
    replace_one_of(
        p,
        [
            (
                "                Statistics.load();\n"
                "                Statistics.updateDay(Calendar.getInstance());\n"
                "                tvStatistics.setText(Statistics.getText(MainActivity.this));\n",
                "                Statistics.load();\n"
                "                Statistics.updateDay(Calendar.getInstance());\n"
                "                tvStatistics.setText(Statistics.getText(MainActivity.this));\n"
                "                accountStatistics.refresh();\n",
            ),
            (
                "                Statistics.load();\n"
                "                Statistics.updateDay(Calendar.getInstance());\n"
                "                setStatisticsText();\n",
                "                Statistics.load();\n"
                "                Statistics.updateDay(Calendar.getInstance());\n"
                "                setStatisticsText();\n"
                "                accountStatistics.refresh();\n",
            ),
        ],
        "MainActivity onResume refresh",
    )
    # 主面板按钮恢复为: 好友统计 / 信息记录 (不是钉钉贴水入口)
    replace_once(
        p,
        "        } else if (v.getId() == R.id.btn_info_log) {\n"
        "            data += DdWater.getLogFile().getAbsolutePath();\n"
        "            autoScroll = true;\n"
        "        } else if (v.getId() == R.id.btn_friend_watch) {\n"
        "            selectDdSettingUid();\n"
        "            return;\n",
        "        } else if (v.getId() == R.id.btn_info_log) {\n"
        "            data += FileUtil.getInfoLogFile().getAbsolutePath();\n"
        "        } else if (v.getId() == R.id.btn_friend_watch) {\n"
        "            selectFriendWatchUid();\n"
        "            return;\n",
        "restore friend/info shortcuts",
    )
    # 启动弹窗移除, 改成三点菜单里的“提示”
    replace_once(
        p,
        "        AlertDialog.Builder builder = new AlertDialog.Builder(this);\n"
        "        builder.setTitle(R.string.tips);\n"
        "        // 启动提示（含更新日志）内容较大，放在 res/raw/start_message.txt，避免 strings.xml 超大字符串触发 STRING_TOO_LARGE\n"
        "        builder.setMessage(readRawText(R.raw.start_message));\n"
        "        builder.setPositiveButton(R.string.btn_understood, (dialog, which) -> dialog.dismiss());\n"
        "        AlertDialog alertDialog = builder.create();\n"
        "        alertDialog.show();\n"
        "        Button positiveButton = alertDialog.getButton(DialogInterface.BUTTON_POSITIVE);\n"
        "        if (positiveButton != null) {\n"
        "            positiveButton.setTextColor(ContextCompat.getColor(this, R.color.button));\n"
        "        }\n",
        "",
        "remove startup tips dialog",
    )
    replace_once(
        p,
        "    /* 新UI设置在WebView中: 首次创建需初始化Chromium内核(耗时数百毫秒), 趁主界面空闲提前触发, 进程内后续WebView(含旧UI切新UI)即省去冷启动 */\n",
        "    /** 提示与更新日志(原启动弹窗): 收到三点菜单\"提示\"里查看 */\n"
        "    private void showTipsDialog() {\n"
        "        AlertDialog.Builder builder = new AlertDialog.Builder(this);\n"
        "        builder.setTitle(R.string.tips);\n"
        "        builder.setMessage(readRawText(R.raw.start_message));\n"
        "        builder.setPositiveButton(R.string.btn_understood, (dialog, which) -> dialog.dismiss());\n"
        "        AlertDialog alertDialog = builder.create();\n"
        "        alertDialog.show();\n"
        "        Button positiveButton = alertDialog.getButton(DialogInterface.BUTTON_POSITIVE);\n"
        "        if (positiveButton != null) {\n"
        "            positiveButton.setTextColor(ContextCompat.getColor(this, R.color.button));\n"
        "        }\n"
        "    }\n\n"
        "    /* 新UI设置在WebView中: 首次创建需初始化Chromium内核(耗时数百毫秒), 趁主界面空闲提前触发, 进程内后续WebView(含旧UI切新UI)即省去冷启动 */\n",
        "add showTipsDialog",
    )
    replace_once(
        p,
        "        menu.add(0, 7, 13, R.string.export_runtime_log_file);\n"
        "        menu.add(0, 10, 14, R.string.hide_the_application_icon).setCheckable(true).setChecked(state > PackageManager.COMPONENT_ENABLED_STATE_ENABLED);\n"
        "        menu.add(0, 11, 15, R.string.language_simplified_chinese).setCheckable(true).setChecked(AppConfig.INSTANCE.getLanguageSimplifiedChinese());\n"
        "        menu.add(0, 12, 16, R.string.settings);\n",
        "        menu.add(0, 7, 13, R.string.export_runtime_log_file);\n"
        "        // 提示/更新日志入口: 放在查看日志附近(原启动弹窗不再自动弹出)\n"
        "        menu.add(0, 17, 14, R.string.tips);\n"
        "        menu.add(0, 10, 15, R.string.hide_the_application_icon).setCheckable(true).setChecked(state > PackageManager.COMPONENT_ENABLED_STATE_ENABLED);\n"
        "        menu.add(0, 11, 16, R.string.language_simplified_chinese).setCheckable(true).setChecked(AppConfig.INSTANCE.getLanguageSimplifiedChinese());\n"
        "        menu.add(0, 12, 17, R.string.settings);\n",
        "menu add 提示",
    )
    replace_once(
        p,
        "            case 7:\n"
        "                File allLogFile = FileUtil.exportFile(FileUtil.getRuntimeLogFile());\n"
        "                if (allLogFile != null) {\n"
        "                    ToastUtil.show(this, \"文件已导出到: \" + allLogFile.getPath());\n"
        "                }\n"
        "                break;\n\n"
        "            case 8:",
        "            case 7:\n"
        "                File allLogFile = FileUtil.exportFile(FileUtil.getRuntimeLogFile());\n"
        "                if (allLogFile != null) {\n"
        "                    ToastUtil.show(this, \"文件已导出到: \" + allLogFile.getPath());\n"
        "                }\n"
        "                break;\n\n"
        "            case 17:\n"
        "                showTipsDialog();\n"
        "                break;\n\n"
        "            case 8:",
        "case 17 showTipsDialog",
    )


def patch_dashboard_layout(source: Path):
    # 面板布局从 base 复制, 若上游改了 HomeShortcutView 绑定的文案则在这里兜底
    p = source / "app/src/main/java/io/github/Dragon813/sesame/ui/home/HomeDashboardLayout.java"
    replace_once(
        p,
        "bind(R.id.btn_friend_watch, R.string.dd_sticker_water, R.string.home_friend_description);",
        "bind(R.id.btn_friend_watch, R.string.friend_watch, R.string.home_friend_description);",
        "home friend label",
    )
    replace_once(
        p,
        "bind(R.id.btn_info_log, R.string.dd_record, R.string.home_info_description);",
        "bind(R.id.btn_info_log, R.string.info_log, R.string.home_info_description);",
        "home info label",
    )


def patch_extensions(source: Path):
    p = source / "app/src/main/java/io/github/Dragon813/sesame/model/extensions/ExtensionsHandle.java"
    replace_once(
        p,
        "import io.github.Dragon813.sesame.util.Log;",
        "import io.github.Dragon813.sesame.model.task.antMember.MemberPointLedger;\n"
        "import io.github.Dragon813.sesame.model.task.antOrchard.OrchardFertilizerLedger;\n"
        "import io.github.Dragon813.sesame.util.AccountDailyStatistics;\n"
        "import io.github.Dragon813.sesame.util.Log;",
        "ExtensionsHandle imports",
    )
    replace_once(
        p,
        "            case \"setCustomWalkPathIdQueue\":\n"
        "                if (Objects.equals(\"addCustomWalkPathIdQueue\", fun)) {\n"
        "                    addCustomWalkPathIdQueue((String) data);\n"
        "                } else if (Objects.equals(\"clearCustomWalkPathIdQueue\", fun)) {\n"
        "                    clearCustomWalkPathIdQueue();\n"
        "                }\n"
        "                break;\n"
        "        }\n"
        "    }",
        "            case \"setCustomWalkPathIdQueue\":\n"
        "                if (Objects.equals(\"addCustomWalkPathIdQueue\", fun)) {\n"
        "                    addCustomWalkPathIdQueue((String) data);\n"
        "                } else if (Objects.equals(\"clearCustomWalkPathIdQueue\", fun)) {\n"
        "                    clearCustomWalkPathIdQueue();\n"
        "                }\n"
        "                break;\n"
        "            // 记账面板同步桥(移植): 面板请求当前账号账本数据\n"
        "            case \"accountDailyStatistics\":\n"
        "                if (AccountDailyStatistics.SYNC_METHOD.equals(fun)) {\n"
        "                    MemberPointLedger.sync(true);\n"
        "                    OrchardFertilizerLedger.sync(true);\n"
        "                }\n"
        "                break;\n"
        "        }\n"
        "    }",
        "ExtensionsHandle accountDailyStatistics",
    )


def patch_tasks(source: Path):
    p = source / "app/src/main/java/io/github/Dragon813/sesame/model/task/antMember/AntMember.java"
    replace_one_of(
        p,
        [
            (
                "                        pointTreasureBox.getValue());\n"
                "            }\n"
                "        }\n"
                "        catch (Throwable t) {",
                "                        pointTreasureBox.getValue());\n"
                "            }\n"
                "            // 会员积分账本同步(移植)\n"
                "            MemberPointLedger.sync(false);\n"
                "        }\n"
                "        catch (Throwable t) {",
            ),
            (
                "                        pointTreasureBox.getValue());\n"
                "            }\n"
                "            // 芝麻粒乐游记(放在最后执行, 避免长耗时任务拖住前面的会员功能)\n"
                "            if (sesameLeYouJi.getEnabledField().getValue()) {\n"
                "                sesameLeYouJi.run();\n"
                "            }\n"
                "            // 赚工分\n"
                "            if (zhuanGongFen.getEnabledField().getValue()) {\n"
                "                zhuanGongFen.run();\n"
                "            }\n"
                "        }\n"
                "        catch (Throwable t) {",
                "                        pointTreasureBox.getValue());\n"
                "            }\n"
                "            // 芝麻粒乐游记(放在最后执行, 避免长耗时任务拖住前面的会员功能)\n"
                "            if (sesameLeYouJi.getEnabledField().getValue()) {\n"
                "                sesameLeYouJi.run();\n"
                "            }\n"
                "            // 赚工分\n"
                "            if (zhuanGongFen.getEnabledField().getValue()) {\n"
                "                zhuanGongFen.run();\n"
                "            }\n"
                "            // 会员积分账本同步(移植)\n"
                "            MemberPointLedger.sync(false);\n"
                "        }\n"
                "        catch (Throwable t) {",
            ),
        ],
        "AntMember sync",
        required=False,
    )
    # v2.1.6+: run() 末尾可能新增任务块，精确锚点未命中时结构化插到 run() 的 catch 前
    text = p.read_text(encoding="utf-8")
    if "MemberPointLedger.sync(false);" not in text:
        run_at = text.index("    public void run() {")
        catch_at = text.index("\n        }\n        catch (Throwable t) {", run_at)
        insert = "\n            // 会员积分账本同步(移植)\n            MemberPointLedger.sync(false);"
        text = text[:catch_at] + insert + text[catch_at:]
        p.write_text(text, encoding="utf-8")
        print("patch: AntMember sync via structural fallback")
    p = source / "app/src/main/java/io/github/Dragon813/sesame/model/task/antOrchard/AntOrchard.java"
    replace_once(
        p,
        "            // 农场信息记录\n"
        "            orchardInfo();\n\n\n"
        "        } catch (Throwable t) {",
        "            // 农场信息记录\n"
        "            orchardInfo();\n\n"
        "            // 庄园肥料账本同步(移植)\n"
        "            OrchardFertilizerLedger.sync(false);\n\n"
        "        } catch (Throwable t) {",
        "AntOrchard sync",
    )


def patch_toast(source: Path, panel_from: Path):
    # 以最新已修补的 Toast 为准; 同时保留新版本可能新增的其它方法
    src = panel_from / "app/src/main/java/io/github/Dragon813/sesame/hook/Toast.java"
    dst = source / "app/src/main/java/io/github/Dragon813/sesame/hook/Toast.java"
    if src.exists():
        shutil.copy2(src, dst)
        print("copy: Toast.java (with non-hooked fallback)")


def patch_local_customizations(source: Path):
    # 去水印: BaseActivity 不要再加 WatermarkView
    p = source / "app/src/main/java/io/github/Dragon813/sesame/ui/BaseActivity.java"
    replace_once(
        p,
        "    @Override\n"
        "    public void setContentView(int layoutResID) {\n"
        "        super.setContentView(layoutResID);\n"
        "        addWatermark();\n"
        "    }\n"
        "    \n"
        "    /**\n"
        "     * 添加全局水印\n"
        "     */\n"
        "    private void addWatermark() {\n"
        "        try {\n"
        "            ViewGroup rootView = findViewById(android.R.id.content);\n"
        "            if (rootView != null && watermarkView == null) {\n"
        "                watermarkView = new WatermarkView(this);\n"
        "                FrameLayout.LayoutParams params = new FrameLayout.LayoutParams(\n"
        "                        ViewGroup.LayoutParams.MATCH_PARENT,\n"
        "                        ViewGroup.LayoutParams.MATCH_PARENT\n"
        "                );\n"
        "                rootView.addView(watermarkView, params);\n"
        "            }\n"
        "        } catch (Exception e) {\n"
        "            // 静默处理，不影响主要功能\n"
        "        }\n"
        "    }\n",
        "    @Override\n"
        "    public void setContentView(int layoutResID) {\n"
        "        super.setContentView(layoutResID);\n"
        "    }\n",
        "BaseActivity remove watermark",
    )
    p = source / "app/src/main/java/io/github/Dragon813/sesame/util/WatermarkUtil.java"
    replace_once(
        p,
        "private static final String WATERMARK_TEXT = \"免费模块 交流QQ群:694474777\";",
        "private static final String WATERMARK_TEXT = \"\";",
        "WatermarkUtil empty",
    )
    p = source / "app/src/main/java/io/github/Dragon813/sesame/hook/ApplicationHook.java"
    replace_once(
        p,
        "Log.record(\"模块版本：\" + modelVersion + \"（交流更新QQ群：694474777）\");",
        "Log.record(\"模块版本：\" + modelVersion);",
        "ApplicationHook remove QQ",
    )
    p = source / "app/src/main/java/io/github/Dragon813/sesame/dingtalk/DdTaskRunner.java"
    if p.exists():
        replace_once(
            p,
            "DdRecord.record(\"\", \"模块版本：\" + BuildConfig.VERSION_NAME + \"（交流更新QQ群：694474777）\");",
            "DdRecord.record(\"\", \"模块版本：\" + BuildConfig.VERSION_NAME);",
            "DdTaskRunner remove QQ",
        )
    p = source / "app/src/main/res/raw/start_message.txt"
    if p.exists():
        text = p.read_text(encoding="utf-8")
        p.write_text(text.replace("Q群694474777，", "", 1), encoding="utf-8")
        print("clean: raw/start_message.txt QQ")


def patch_package_name(source: Path, app_id: str):
    """改 applicationId，避免与官方同名；同步改钉钉侧硬编码的模块包名常量。"""
    old_id = "io.github.Dragon813.sesame"
    if not app_id or app_id == old_id:
        return
    p = source / "app/build.gradle"
    text = p.read_text(encoding="utf-8")
    text = text.replace('applicationId "io.github.Dragon813.sesame"', 'applicationId "' + app_id + '"')
    text = text.replace("applicationId 'io.github.Dragon813.sesame'", "applicationId '" + app_id + "'")
    p.write_text(text, encoding="utf-8")
    base = source / "app/src/main/java/io/github/Dragon813/sesame"
    for rel in ["dingtalk/DdAccountSwitchBridge.java", "dingtalk/DdHostEntry.java", "dingtalk/DdEmotionObserver.java"]:
        fp = base / rel
        if fp.exists():
            t = fp.read_text(encoding="utf-8")
            t = t.replace('MODULE_PACKAGE = "io.github.Dragon813.sesame"', 'MODULE_PACKAGE = "' + app_id + '"')
            fp.write_text(t, encoding="utf-8")
    print("patch: applicationId -> " + app_id)


def main():
    here = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, help="new upstream source root")
    ap.add_argument("--panel-from", default=str(here), help="repo containing the panel (default: this repo)")
    ap.add_argument("--app-id", default="io.github.dufq057.sesame", help="new applicationId (default: io.github.dufq057.sesame)")
    args = ap.parse_args()
    source = Path(args.source).resolve()
    panel_from = Path(args.panel_from).resolve()
    if not (source / "app/src/main").exists():
        raise SystemExit(f"bad source: {source}")
    copy_panel(panel_from, source)
    patch_main_activity(source)
    patch_dashboard_layout(source)
    patch_extensions(source)
    patch_tasks(source)
    patch_toast(source, panel_from)
    patch_local_customizations(source)
    patch_package_name(source, args.app_id)
    print("DONE. Next: compile + inspect git diff for new upstream UI ids.")


if __name__ == "__main__":
    try:
        main()
    except PatchError as e:
        print("PATCH FAILED:", e, file=sys.stderr)
        sys.exit(1)
