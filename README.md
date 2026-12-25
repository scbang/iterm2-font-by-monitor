# iterm2-font-by-monitor

iTerm2 창을 다른 모니터로 옮기면 그 모니터에 맞는 글꼴 크기로 자동으로 바꾸는 스크립트다. 글꼴 종류와 창 크기는 그대로 두고, 탭과 분할 창마다 따로 적용한다.

## 설치

1. iTerm2의 Settings → General → Magic에서 Enable Python API를 켠다.
2. 스크립트를 자동 실행 폴더에 넣는다.

   ```sh
   dir="$HOME/Library/Application Support/iTerm2/Scripts/AutoLaunch"
   mkdir -p "$dir" && cp font_by_monitor.py "$dir/"
   ```

3. iTerm2를 다시 시작한다. Python 런타임을 설치하라는 안내가 나오면 설치한다.

## 설정

설정이 없으면 모니터 해상도로 크기를 정한다. 직접 정하려면 `~/.config/iterm2-font-by-monitor.json`을 만든다. 저장하면 바로 반영된다.

```sh
mkdir -p ~/.config && cp config.example.json ~/.config/iterm2-font-by-monitor.json
```

모니터 이름은 스크립트 옆의 `font_by_monitor.log`에 찍힌다. macOS 언어에 따라 내장 디스플레이 이름이 다르다. 이름이 같은 모니터가 두 대면 `이름#번호`로 구분한다.

## 테스트

```sh
python3 test_font_by_monitor.py
```

## 버전과 릴리스

버전은 `font_by_monitor.py`에 적는다. 새 버전을 낼 때는 이 값을 올리고 `CHANGELOG.md`에 같은 버전의 항목을 쓴다. `main`에 올라가 CI를 통과하면 태그와 GitHub Release가 자동으로 만들어진다.

## 라이선스

[MIT](LICENSE)
