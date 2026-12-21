# install: sync the env, check the tool runs. (~10s)
Output tapes/install.gif
Set Shell "bash"
Set FontSize 18
Set Width 1100
Set Height 540
Set Padding 20
Set Theme "Catppuccin Mocha"
Set TypingSpeed 35ms

Hide
Type "clear" Enter
Show
Type "uv sync" Enter
Sleep 3s
Type "uv run tremorz --help | head -n 6" Enter
Sleep 3s
Sleep 1.5s
