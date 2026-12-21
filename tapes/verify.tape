# correctness: same stdout, even at level 10. (~13s)
Output tapes/verify.gif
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
Type "uv run tremorz examples/demo.py -o out.py --level 10" Enter
Sleep 2.5s
Type "diff <(uv run python examples/demo.py) <(uv run python out.py) && echo SAME OUTPUT" Enter
Sleep 4s
Sleep 1.5s
