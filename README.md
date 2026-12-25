# iterm2-font-by-monitor

[한국어](README.ko.md)

An iTerm2 Python API script that changes the font size when you move a window to another monitor. It keeps the font family and the window size, and handles each tab and split pane separately.

## Install

1. In iTerm2, turn on Settings → General → Magic → Enable Python API.
2. Copy the script to the AutoLaunch folder.

   ```sh
   dir="$HOME/Library/Application Support/iTerm2/Scripts/AutoLaunch"
   mkdir -p "$dir" && cp font_by_monitor.py "$dir/"
   ```

3. Restart iTerm2. Install the Python runtime if it asks.

## Settings

Without settings, the size depends on the monitor's resolution. To choose sizes yourself, create `~/.config/iterm2-font-by-monitor.json`. Changes apply as soon as you save.

```sh
mkdir -p ~/.config && cp config.example.json ~/.config/iterm2-font-by-monitor.json
```

Monitor names are written to `font_by_monitor.log` next to the script. The name of the built-in display depends on the macOS language. Two monitors with the same name are told apart as `name#number`. Log messages are in Korean.

## License

[MIT](LICENSE)
