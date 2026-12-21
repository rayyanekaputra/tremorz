# levels: watch the size change as passes stack. (~13s)
Output tapes/levels.gif
Set Shell "bash"
Set FontSize 18
Set Width 1100
Set Height 560
Set Padding 20
Set Theme "Catppuccin Mocha"
Set TypingSpeed 30ms

Hide
Type "clear" Enter
Show
Type "for L in 1 3 4 10; do uv run tremorz examples/demo.py -o out.py --level $L; done" Enter
Sleep 7s
Sleep 2s
