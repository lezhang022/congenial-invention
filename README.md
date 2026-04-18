# congenial-invention
学习好玩的程序逻辑

## WeChat mini-program reversing

Tools for unpacking `.wxapkg` files live in [`tools/`](tools/README.md).

Quick start:

```bash
python3 tools/unpack_wxapkg.py PATH/TO/__APP__.wxapkg -o unpacked/main
# PC WeChat packages are encrypted; pass --wxid wx...
```

Drop `.wxapkg` files into the repo root (they are gitignored).

