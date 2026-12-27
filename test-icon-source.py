import re, subprocess, time, xml.etree.ElementTree as ET
from pathlib import Path
def adb(*args):
    return subprocess.check_output(['adb', *args], timeout=60)
def shell(cmd):
    return adb('shell',cmd).decode()
def capture(name):
    time.sleep(2)
    Path('evidence/'+name+'.png').write_bytes(adb('exec-out','screencap','-p'))
    shell("uiautomator dump /sdcard/window.xml")
    data=adb('exec-out','cat','/sdcard/window.xml')
    Path('evidence/'+name+'.xml').write_bytes(data)
    root=ET.fromstring(data)
    print(name,[x.get('text') for x in root.iter('node') if x.get('text')])
    return root
def tap(root,label):
    node=next(x for x in root.iter('node') if x.get('text')==label)
    a,b,c,d=map(int,re.findall(r'\d+',node.get('bounds')))
    shell(f'input tap {(a+c)//2} {(b+d)//2}')
def start():
    print(shell('am start -W -a android.intent.action.VIEW -d lawnchair://settings/general-themedicons -n app.lawnchair.debug/app.lawnchair.ui.preferences.PreferenceActivity'))
start()
root=capture('initial')
tap(root,'Home screen')
root=capture('home')
tap(root,'Themed icon pack')
tap(capture('picker'),'Lawnicons')
label='Icons from supported apps'
tap(capture('enabled'),label)
root=capture('disabled')
shell('am force-stop app.lawnchair.debug')
start()
root=capture('restart')
tap(root,'Enforce themed icons')
tap(capture('enforce'),'Enforce themed icons')
tap(capture('restored'),label)
capture('reenabled')
