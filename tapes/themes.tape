# name themes: def greet(...) -> def greet(corgi, ...). (~11s)
Output tapes/themes.gif
Set Shell "bash"
Set FontSize 18
Set Width 1100
Set Height 540
Set Padding 20
Set Theme "Catppuccin Mocha"
Set TypingSpeed 30ms

Hide
Type "clear" Enter
Show
Type "uv run tremorz examples/demo.py -o out.py --function-names dogs" Enter
Sleep 2.5s
Type "grep -n 'def\\|for' out.py" Enter
Sleep 3s
Sleep 1.5s
