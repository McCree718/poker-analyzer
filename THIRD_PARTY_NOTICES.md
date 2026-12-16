# Third-party notices and source code

Poker Analyzer uses Qt and the Qt for Python libraries (PySide6 and Shiboken6). The Windows release uses the open-source LGPLv3 option for these libraries. The accompanying GPLv3 and LGPLv3 texts are included in the release's `licenses` directory. These notices describe bundled third-party components and their terms.

| Component | Source and license information for the reference Windows build |
|---|---|
| Qt 6.12.1 | [Qt 6.12.1 source archives](https://download.qt.io/archive/qt/6.12/6.12.1/single/) and [Qt licensing information](https://doc.qt.io/qt-6/licensing.html) |
| PySide6 and Shiboken6 6.12.1 | [Qt for Python 6.12.1 source](https://code.qt.io/cgit/pyside/pyside-setup.git/tree/?h=v6.12.1) and [Qt for Python license notices](https://doc.qt.io/qtforpython-6/licenses.html) |
| CPython 3.12.16 | [CPython source](https://github.com/python/cpython/tree/v3.12.16), [PSF license](https://docs.python.org/3.12/license.html), and the license from the interpreter used for the build |
| PyInstaller 6.22.3 | [PyInstaller license and bootloader exception](https://pyinstaller.org/en/stable/license.html), also included in the release |

Qt DLLs and Python binding modules are stored separately under `_internal/PySide6` and `_internal/shiboken6`. Users may replace them with compatible builds. Retain the accompanying notices and license texts when redistributing the archive.

## 第三方组件

Windows 发布包使用 Qt、PySide6、Shiboken6 和 Python。发布包的 `licenses` 文件夹包含许可文本，上表提供对应版本的源代码链接。Qt 库文件随发布包分开提供，可以替换为兼容版本。
