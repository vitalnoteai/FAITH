# Checking a screen against its design

    cp -r ../../docs/design/faith /tmp/design && (cd /tmp/design/1.3 && node build.cjs)
    FAITH_HTTP=1 FAITH_AGENCY=myagency PORT=8080 python3 -m faith.serve &
    node look.cjs --design /tmp/design --app http://127.0.0.1:8080 --login cody:PASSWORD --out /tmp/look OP01=/ CL01=/patients/MU-0001

It saves the design and the app side by side and lists what differs. Words and numbers differ because the design uses its own examples. The layout, sizes, colors and pieces shouldn't.
