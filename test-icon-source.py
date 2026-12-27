import re, subprocess, time, xml.etree.ElementTree as ET
from pathlib import Path
def adb(*args):
    return subprocess.check_output(['adb', *args], timeout=60)
def shell(cmd):
    return adb('shell',cmd).decode()
def capture(name):
    time.sleep(2)
    shell("uiautomator dump /sdcard/window.xml")
    data=adb('exec-out','cat','/sdcard/window.xml')
    Path('evidence/'+name+'.xml').write_bytes(data)
    Path('evidence/'+name+'.png').write_bytes(adb('exec-out','screencap','-p'))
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
if not any(x.get('text')=='Home screen' for x in root.iter('node')):
    tap(root,'General')
    tap(capture('general'),'Themed icons')
    root=capture('initial2')
assert not any(x.get('text')=='Icons from supported apps' for x in root.iter('node')), 'Theming preference was not restored'
tap(root,'Home screen')
before=capture('before-select')
assert sum(x.get('text') == 'Off' for x in before.iter('node')) == 2, 'Pack preference was not restored'
tap(before, 'Themed icon pack')
tap(capture('initial-picker'), 'Off')
root=capture('home')
assert sum(x.get('text') == 'Off' for x in root.iter('node')) == 2
tap(root,'Themed icon pack')
tap(capture('picker'),'Lawnicons')
label='Icons from supported apps'
def center(node):
    a,b,c,d=map(int,re.findall(r'\d+',node.get('bounds')))
    return (a+c)//2,(b+d)//2

def check_pack_first(root):
    labels=[x.get('text') for x in root.iter('node')]
    assert labels.index('Themed icon pack') < labels.index(label),labels

root=capture('app-first')
handles=sorted([center(x) for x in root.iter('node') if x.get('content-desc')=='Drag indicator'],key=lambda xy:xy[1])
(x1,y1),(x2,y2)=handles
shell(f'input draganddrop {x2} {y2} {x1} {y1-25} 900')
root=capture('enabled')
check_pack_first(root)
tap(root,label)
root=capture('disabled')
shell('am force-stop app.lawnchair.debug')
start()
root=capture('restart')
tap(root,'Enforce themed icons')
tap(capture('enforce'),'Enforce themed icons')
root=capture('restored')
def drawer(name):
    shell('input keyevent KEYCODE_HOME')
    capture(name+'-home')
    for retry in range(3):
        shell('am start -W -a android.intent.action.ALL_APPS -f 0x10200000 -n app.lawnchair.debug/app.lawnchair.LawnchairLauncher')
        root=capture(name+'-drawer')
        if any(x.get('text','').startswith('App icon') for x in root.iter('node')):
            return root
    raise AssertionError('Fixture not visible in '+name)

def switch(name):
    start()
    return capture(name)

shell('cmd package set-home-activity app.lawnchair.debug/app.lawnchair.LawnchairLauncher')
def app_node(root):
    return next((x for x in root.iter('node') if x.get('text','').startswith('App icon')),None)
for attempt in range(3):
    drawer('homeOnly')
    time.sleep(3)
    apps=capture('homeOnly-drawer')
    if app_node(apps) is None:
        continue
    x,y=center(app_node(apps))
    shell(f'input draganddrop {x} {y} 540 1170 1600')
    time.sleep(2)
    shell('input keyevent KEYCODE_HOME')
    if app_node(capture('homeOnly-pinned')) is not None:
        break
else:
    raise AssertionError('Test shortcut missing on home screen')
tap(switch('homeOnly-state'), 'Home screen and app drawer')
capture('pack-state')
drawer('pack')
tap(switch('both'),label)
capture('reenabled')
drawer('app')
for name,checked,enabled in [('home','true','false'),('enabled','true','true'),('disabled','false','true'),('restart','false','true'),('enforce','false','false'),('restored','false','true'),('reenabled','true','true')]:
    if name != 'home' and name != 'enforce':
        check_pack_first(ET.parse('evidence/'+name+'.xml'))
    switchNode=next(x for x in ET.parse('evidence/'+name+'.xml').iter('node') if x.get('checkable')=='true')
    assert (switchNode.get('checked'),switchNode.get('enabled'))==(checked,enabled),name

tap(switch('both-enabled'), 'Home screen')
shell('input keyevent KEYCODE_HOME')
capture('homeOnly-enabled')
tap(switch('home-enabled'), label)
shell('input keyevent KEYCODE_HOME')
capture('homeOnly-disabled')

shell('cmd uimode night yes')
time.sleep(3)
capture('dark-disabled')
tap(switch('dark-settings'),label)
shell('input keyevent KEYCODE_HOME')
capture('dark-enabled')
shell('cmd uimode night no')
time.sleep(3)
capture('light-enabled')
check_pack_first(switch('final'))
