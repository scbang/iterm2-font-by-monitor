# iterm2-font-by-monitor

[한국어](README.ko.md)

An iTerm2 Python API script that changes the font size when you move a window to another monitor. It keeps the font family and the window size, and handles each tab and split pane separately.

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/scbang/iterm2-font-by-monitor/main/install.sh | sh
```

Or clone the repository and run `./install.sh`. Then:

1. In iTerm2, turn on Settings → General → Magic → Enable Python API.
2. Restart iTerm2. Install the Python runtime if it asks.

Run the same command again to update. To remove it, run `./install.sh --uninstall`, or add `-s -- --uninstall` after `sh` in the command above.

## Settings

Without settings, the size depends on the monitor's resolution. To choose sizes yourself, create `~/.config/iterm2-font-by-monitor.json`. Changes apply as soon as you save.

```sh
mkdir -p ~/.config && cp config.example.json ~/.config/iterm2-font-by-monitor.json
```

You can also do it inside iTerm2: set the size with `⌘+` and `⌘-`, right-click the terminal and choose **Save Font Size for This Monitor**. Other windows on that monitor follow immediately.

Monitor names are written to `font_by_monitor.log` next to the script. The name of the built-in display depends on the macOS language. Two monitors with the same name are told apart as `name#number`.

## Language

Menus and log messages follow the macOS language, in English or Korean. To switch, right-click the terminal and choose **모니터별 글꼴: 한국어로 바꾸기** or **Font by Monitor: Switch to English**, or set `"language"` to `"en"` or `"ko"` in the settings file.

## License

[MIT](LICENSE)
