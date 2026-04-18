# wxapkg toolchain

Minimal Python tools to unpack WeChat mini-program `.wxapkg` files.

## Getting a `.wxapkg`

These packages are not downloadable from a share link. You need to open the
mini-program once on a device where you control the filesystem, then copy the
file out.

- **Android (rooted or Shizuku/MT Manager):**
  `/data/data/com.tencent.mm/MicroMsg/<user_hash>/appbrand/pkg/<appid>_<ver>.wxapkg`
- **Android emulator** (雷电/夜神/MuMu): same path, accessible without root.
- **PC WeChat (Windows):**
  `C:\Users\<you>\Documents\WeChat Files\Applet\<wxid>\<ver>\__APP__.wxapkg`
  PC files are encrypted; you will need the mini-program's `wxid` (visible in
  the folder name) for `--wxid`.

Drop the file(s) into the repo root (they are gitignored) and run the tools.

## Usage

```bash
# Mobile (unencrypted): single main package
python3 tools/unpack_wxapkg.py _APP__.wxapkg -o unpacked/main

# PC (encrypted): pass the wxid
python3 tools/unpack_wxapkg.py __APP__.wxapkg --wxid wx1234abcd5678ef90 \
    -o unpacked/main

# With subpackages
python3 tools/unpack_wxapkg.py main.wxapkg        -o unpacked/main
python3 tools/unpack_wxapkg.py sub_a.wxapkg       -o unpacked/sub_a
python3 tools/unpack_wxapkg.py sub_b.wxapkg       -o unpacked/sub_b
python3 tools/merge_subpackages.py unpacked/main unpacked/sub_a unpacked/sub_b \
    -o unpacked/merged
```

## After unpacking

You get the raw files as they are shipped to the client:

- `app-config.json` — merged `app.json` + every page's config. Page routes
  and tabbar live here.
- `app-service.js` — concatenated + compiled JS for all pages (runs in the
  JSCore service thread).
- `page-frame.html` — the WebView template; embedded `<script>`s carry the
  per-page WXML render function and style info.
- `*.wxss` — page styles (may be plain-text).
- `images/`, fonts, etc.

Reverse-engineering tips:

- `grep -n "pages/" unpacked/merged/app-config.json` to enumerate routes.
- `grep -rnE "https?://" unpacked/merged` to find backend endpoints.
- Run `app-service.js` through a JS beautifier (`npx prettier --parser babel`
  or `js-beautify`). The bundle uses `define("pages/.../index.js", ...)` /
  `require(...)` shims — each page's code is in its own `define()` block.
- For WXML recovery, `page-frame.html` has a `__wxAppCode__["pages/x.wxml"]`
  entry that, when re-executed, re-emits the original tag tree. There are
  published decompilers (search "wxappUnpacker wxml") if you need it fully
  restored, but for most analysis you can read the compiled form directly.

## Limitations

- This tool does not re-synthesize `.wxml` / `.wxss` / per-page `.js` source
  files. It extracts them in the form the runtime consumes.
- It does not defeat extra in-app obfuscation (string encryption, control-flow
  flattening) if the developer applied it on top of the standard compile.
