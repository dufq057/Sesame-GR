# Home 记账面板移植流程（每次新版本照此执行）

目标：上游发布新版（如 v2.1.3）时，把「Home 记账面板」和本地定制一并移植过去，产出可安装的签名 APK。

## 输入

- 上游新 APK（例如 `Sesame-Normal-v2.1.2-signed.apk`）
- 当前已含面板的仓库：`F:\AI\Sesame-GR-dev`（默认面板源）
- 签名密钥：`F:\AI\keys\dufq-sesame.jks`（alias `dufq`，口令 `dufq057sesame`）

## 流程

### 1. 从 APK 确定上游源码版本

```bash
# 解出构建 revision（version-control-info.textproto）
unzip -p <新APK> META-INF/version-control-info.textproto
# 得到比如 revision: "158136535b22b0f8e936eb80e9fe876f00a1ab41"

# 确认版本号
F:/AI/android-sdk/build-tools/34.0.0/aapt.exe dump badging <新APK> | grep -E "package:|versionName"
```

### 2. 拉对应源码到临时工作区

优先 `git fetch upstream <revision>`；GitHub 直连不稳时用 codeload 压缩包：

```bash
curl -sL --noproxy '*' -o F:/AI/tmp/sesame-new.tar.gz \
  https://codeload.github.com/Dragon813/Sesame-GR/tar.gz/<revision>
tar -xzf /f/AI/tmp/sesame-new.tar.gz -C F:/AI/tmp/sesame-new-src
```

### 3. 机械移植

```bash
python F:/AI/Sesame-GR-dev/tools/port_home_dashboard.py \
  --source F:/AI/tmp/sesame-new-src/<解压目录>
```

脚本做这些事：

- 复制面板 15 个类：`ui/home/*`(10)、`AccountDailyStatistics`、`MemberPointLedger`、`OrchardFertilizerLedger`
- 复制资源：`activity_main.xml`（仪表盘）、`home_orchard_statistics.xml`、`home_*` 字符串、两张插画
- `MainActivity` 挂 `HomeAccountStatistics`；广播刷新 + `onResume` 刷新
- `ExtensionsHandle` 同步桥、`AntMember`/`AntOrchard` 末尾 `sync(false)`
- `Toast` 非 hooked 进程回退（修配置页 `NoClassDefFoundError: ApplicationHook`）
- 本地定制：去全局水印、去 QQ 群提示
- 主面板按钮保持「好友统计 / 信息记录」；提示弹窗收进三点菜单「提示」
- 包名改为 `io.github.dufq057.sesame`（默认 `--app-id`），同步改 3 处 `MODULE_PACKAGE` 常量

### 4. 检查上游新 UI

脚本不会自动理解上游新增的界面元素。合并后执行：

```bash
cd <新源码目录>
git diff -- app/src/main/java/io/github/Dragon813/sesame/ui/MainActivity.java \
            app/src/main/res/layout/activity_main.xml
```

重点看上游新版本是否在 `activity_main.xml` / `MainActivity.onCreate` 里加了新字段、新按钮、新提示；有则手动补到面板布局/主页代码里（参考 v2.1.2 加 `tv_user_guide`、`tv_github_build` 的处理）。

### 5. 编译 → 签名 → 验证

```bash
# 在带 .git 的仓库里构建，versionCode 才会按提交数递增
gradlew.bat compileNormalDebugJavaWithJavac --no-daemon
gradlew.bat assembleNormalRelease --no-daemon

F:/AI/android-sdk/build-tools/34.0.0/zipalign.exe -f -p 4 <release.apk> <aligned.apk>
F:/AI/android-sdk/build-tools/34.0.0/apksigner.bat sign \
  --ks F:/AI/keys/dufq-sesame.jks --ks-key-alias dufq \
  --ks-pass pass:dufq057sesame --key-pass pass:dufq057sesame \
  --out <成品>.apk <aligned.apk>
```

验证（MuMu / 真机）：

1. 安装、启动，确认不闪退
2. 仪表盘渲染：统计卡、账号统计面板、底部 6 个快捷入口
3. 点「好友统计」→ 好友统计列表；点「信息记录」→ info 日志
4. 三点菜单 →「提示」→ 更新日志弹窗；「使用说明」→ UserGuideActivity
5. `adb logcat -d -b crash` 无 FATAL

### 6. 落入 dev 仓库

```bash
cd F:/AI/Sesame-GR-dev
git checkout -b feature/v<新版>-home-dashboard
# 将第 3~4 步确认过的源码树同步进来，保留 .git / .vscode / 本地未跟踪脚本
git add -A
git commit -m "合并上游 v<新版> 并移植 Home 记账面板"
git push origin feature/v<新版>-home-dashboard   # 或 main
```

## 固定改动点速查

| 文件 | 改动 |
|---|---|
| `ui/MainActivity.java` | import/field、`onCreate` 初始化、广播 refresh、`onResume` refresh；`btn_friend_watch`→`selectFriendWatchUid()`；`btn_info_log`→`FileUtil.getInfoLogFile()`；启动弹窗移入菜单 id=17 |
| `ui/home/HomeDashboardLayout.java` | 绑定按钮文案：`btn_friend_watch→friend_watch`、`btn_info_log→info_log`；新增 `tv_user_guide`/`tv_github_build` 底部行 |
| `res/layout/activity_main.xml` | 仪表盘布局 + `tv_user_guide`、`tv_github_build` |
| `model/extensions/ExtensionsHandle.java` | `accountDailyStatistics` case |
| `model/task/antMember/AntMember.java` | run 末尾 `MemberPointLedger.sync(false)` |
| `model/task/antOrchard/AntOrchard.java` | run 末尾 `OrchardFertilizerLedger.sync(false)` |
| `hook/Toast.java` | `ApplicationHook.getContext()` 包 try/catch，非 hooked 进程用 `ViewAppInfo.getContext()` 弹系统 Toast |
| `ui/BaseActivity.java` | 去掉 `addWatermark()` |
| `util/WatermarkUtil.java` | `WATERMARK_TEXT = ""` |
| `hook/ApplicationHook.java`、`dingtalk/DdTaskRunner.java`、`res/raw/start_message.txt` | 去掉 QQ 群提示 |

## 注意

- 官方签名是 TESTALIA，本地是 `dufq-sesame.jks`；**签名不同，必须先卸载旧包再安装**（配置在 `Android/media` 下，卸载不丢）。
- 自 v2.1.6 起默认包名为 `io.github.dufq057.sesame`（`--app-id` 可改），与官方 `io.github.Dragon813.sesame` 不同，可并存安装；LSPosed 需为新包名重新勾选支付宝。
- 新版如果改了 `activity_main.xml` 的按钮 id/语义，需要手动对应（例如 v2.1.2 曾把好友统计/信息记录改成钉钉贴水，本仓库已恢复成旧语义）。
- `versionCode` 是 `git rev-list --count HEAD`；在非 git 目录构建会是 1，可能触发 `INSTALL_FAILED_VERSION_DOWNGRADE`，务必在仓库内构建。
