# VHS tape: doxxx Research Noir — full live OSINT research case
# Run with: vhs docs/assets/demo.tape

Output docs/assets/demo.gif

Set Shell "zsh"
Set FontFamily "JetBrains Mono, SF Mono, Menlo, Monaco, monospace"
Set FontSize 14
Set LineHeight 1.22
Set Width 1140
Set Height 760
Set Padding 22
Set Margin 16
Set MarginFill "#050505"
Set BorderRadius 12
Set WindowBar Colorful
Set Framerate 24
Set TypingSpeed 35ms

Set Theme {"name":"Research Noir","black":"#09090b","red":"#f43f5e","green":"#10b981","yellow":"#f59e0b","blue":"#38bdf8","magenta":"#a78bfa","cyan":"#2dd4bf","white":"#e4e4e7","brightBlack":"#52525b","brightRed":"#fb7185","brightGreen":"#34d399","brightYellow":"#fbbf24","brightBlue":"#7dd3fc","brightMagenta":"#c4b5fd","brightCyan":"#5eead4","brightWhite":"#fafafa","background":"#09090b","foreground":"#e4e4e7","selection":"#27272a","cursor":"#10b981"}

Hide
Type `export PATH="$PWD/.venv/bin:$PATH"`
Enter
Type `export PROMPT='%F{10}❯%f '`
Enter
Type `rm -f output/antirez.json && clear`
Enter
Sleep 400ms
Show

# Act 1: Live sweep across 455 developer platforms + JSON dossier export
Sleep 400ms
Type `doxxx -u antirez -c dev -v -f json -o output/antirez.json`
Sleep 250ms
Enter

# Wait for the 455-module sweep to stream live hits and finish (~16s)
Sleep 18s

# Act 2: Pivot to community & social handles discovered in bio/profile
Sleep 1s
Type `doxxx -u antirez -m hackernews,bluesky,keybase,medium -v --no-banner`
Sleep 250ms
Enter
Sleep 4.5s

# Act 3: Quick peek at the exported JSON dossier
Sleep 800ms
Type `head -n 18 output/antirez.json`
Sleep 200ms
Enter
Sleep 3.5s
