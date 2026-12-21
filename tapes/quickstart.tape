# quickstart: obfuscate, then run the result. (~11s)
Output tapes/quickstart.gif
Set Shell "bash"
Set FontSize 18
Set Width 1100
Set Height 560
Set Padding 20
Set Theme "Catppuccin Mocha"
Set TypingSpeed 35ms

Hide
Type "clear" Enter
Show
Type "uv run tremorz examples/demo.py -o out.py" Enter
Sleep 3s
Type "uv run python out.py" Enter
Sleep 3s
Sleep 1.5s
