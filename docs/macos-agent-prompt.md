# macOS 安装指令（给 Mac 上的 Agent 的 Prompt）

把下面整段贴给 Mac 上的 Agent。它会先测连通性、再定位 ZCode、下载 release、替换引擎、修签名、复核哈希。

---

你现在接手一台 macOS。任务：把本机 ZCode（Electron 桌面版）的 `resources/glm/zcode.cjs` 替换成 ZCode Pandora 2.0.0 引擎，并在替换后做完整校验。不要改动机器上任何其它文件，不要读取或上传用户会话、配置、密钥。

## 目标参数（全部要逐字核对，不许估算）

```
REPO      = Daozhu1007/ZCode-Pandora
TAG       = v4.0.0-pandora.2.0.0
ZIP_URL   = https://github.com/Daozhu1007/ZCode-Pandora/releases/download/v4.0.0-pandora.2.0.0/ZCode-Pandora-2.0.0-overlay.zip
API_URL   = https://api.github.com/repos/Daozhu1007/ZCode-Pandora/releases/assets/840153681
ZIP_SHA   = a72eb4a1afcd0b81bf55028e47924ed514080dd590f651906c11b71905a3e7bb
ENGINE_SHA= 47aca882efe422e7620e32e439058201527b81e886ae9782cbfbfb491e1fbdff
VENDOR_SHA= 0de95ddd65d7712a3beeccc8ee6de53ea0ce96338eb427e52b2717ba2f3afe19
```

## 0. 连通性预检（github.com 可能不可达，api.github.com 通常可达）

```
curl -sS -m 10 -o /dev/null -w "github %{http_code}\n" "https://github.com/Daozhu1007/ZCode-Pandora"
curl -sS -m 10 -o /dev/null -w "api %{http_code}\n"    "https://api.github.com/repos/Daozhu1007/ZCode-Pandora"
```

- `github 200` → 用 `ZIP_URL` 下载。
- `github` 非 200、`api 200` → 用 `API_URL` + 请求头 `Accept: application/octet-stream` 下载。
- 两个都不通 → 停止，报告「network blocked: github.com / api.github.com 均不可达」。

## 步骤

1. 架构探测：`uname -m`
   `arm64` → 平台目录 `darwin-arm64`；`x86_64` → `darwin-x64`。

2. 找应用：

```
ls -d /Applications/ZCode.app "$HOME/Applications/ZCode.app" 2>/dev/null
mdfind -name "ZCode.app" 2>/dev/null | head
```

3. 读版本：

```
/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$APP/Contents/Info.plist"
```

**如果版本不是 4.0.x：停在这里**，不要替换，直接按报告格式输出「base version = X，与 4.0.0 引擎不兼容」。4.1.x 的引擎结构与 4.0.0 不同，替换会起不来。

4. 定位引擎（两个候选都要查）：

```
ls -l "$APP/Contents/Resources/glm/zcode.cjs" 2>/dev/null
ls -l "$HOME/.zcode/server/glm/$PLATFORM/zcode.cjs" 2>/dev/null
find "$APP" "$HOME/.zcode/server" -name zcode.cjs -path "*/glm/*" 2>/dev/null
```

两条都在时优先改应用包里那份；应用包内没有才改 `~/.zcode/server` 那份。都找不到 → 报告「未找到 glm 引擎，ZCode 可能不是 4.0.0 结构」并停止。

5. 记录原哈希：`shasum -a 256 "$ENGINE"`
   等于 `VENDOR_SHA` 说明是原版；其它值也照实记录（mac 基线可能不同），不阻止替换但必须写进报告。

6. 下载并校验 zip：

```
# 分支 A（github 可达）
curl -sSL -o /tmp/pandora2.zip "$ZIP_URL"

# 分支 B（只有 api 可达）
curl -sSL -H "Accept: application/octet-stream" -o /tmp/pandora2.zip "$API_URL"

shasum -a 256 /tmp/pandora2.zip
```

哈希不等于 `ZIP_SHA` → 停止，报告「asset hash mismatch」。

7. 解压并校验引擎：

```
rm -rf /tmp/pandora2 && mkdir -p /tmp/pandora2
unzip -q /tmp/pandora2.zip -d /tmp/pandora2
shasum -a 256 /tmp/pandora2/engine/zcode.cjs
```

不等于 `ENGINE_SHA` → 停止，报告「engine hash mismatch」。

8. 备份并替换（备份名带时间戳，不要删旧备份）：

```
STAMP=$(date +%Y%m%d-%H%M%S)
cp -p "$ENGINE" "$ENGINE.pre-pandora-$STAMP"
cp -f /tmp/pandora2/engine/zcode.cjs "$ENGINE"
```

9. 品牌文件（存在才改，同样先备份）：

```
BRAND="$APP/Contents/Resources/branding.json"
[ -f "$BRAND" ] && cp -p "$BRAND" "$BRAND.pre-pandora-$STAMP" && cp -f /tmp/pandora2/overlay/resources/branding.json "$BRAND"
```

`~/.zcode/server` 布局没有 branding.json 就跳过，不要新建。

10. 复核替换结果：`shasum -a 256 "$ENGINE"`
    必须等于 `ENGINE_SHA`。不等 → 立即用备份还原，报告「verify failed, rolled back」。

11. 签名修复（只对应用包内那份做）：

```
codesign --verify --deep "$APP" 2>&1
```

损坏就重签并清隔离属性：

```
codesign --force --deep --sign - "$APP"
xattr -dr com.apple.quarantine "$APP"
codesign --verify --deep "$APP"
```

12. 重启并复查：`open -a "$APP"`
    重启后（或等 20 秒）再跑一次 `shasum -a 256 "$ENGINE"`。如果哈希被打回 `VENDOR_SHA` 或其它值，说明应用重新水合了 glm 资源，报告「engine re-hydrated after relaunch」，并给出 `$HOME/.zcode/server/.remote-assets-ready` 是否存在。

## 报告格式（照这个结构输出，不要省略字段）

```
network: github=<code> api=<code> -> used=<direct|api>
app path:
bundle version:
arch / platform dir:
engine path:
engine hash before:
engine hash after:
vendor match: yes/no
zip verified: yes/no
signature: untouched / re-signed / n/a (~/.zcode/server layout)
branding: updated / skipped / absent
relaunch check: stable / re-hydrated / not run
backup path:
errors:
```

任何一步失败都停在那一步，把已完成的字段照实填上，不要继续往下做，也不要自己编造成功结果。
