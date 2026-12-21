# overview: readable in, unreadable out. (~12s)
Output tapes/overview.gif
Set Shell "bash"
Set FontSize 18
Set Width 1100
Set Height 640
Set Padding 20
Set Theme "Catppuccin Mocha"
Set TypingSpeed 35ms

Hide
Type "clear" Enter
Show
Type "cat examples/demo.py" Enter
Sleep 2s
Type "uv run tremorz examples/demo.py -o out.py --level 2 && cat out.py" Enter
Sleep 4s
Sleep 2s
