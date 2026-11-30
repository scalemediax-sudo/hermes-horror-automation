"""Inventory installed Windows browsers and profile labels, never account/session data."""
import json
import os
from pathlib import Path
import re

# The pinned MCP extension transport explicitly supports Chrome and Edge.
CATALOG = {
    'chrome': ('Google Chrome','Google/Chrome/Application/chrome.exe','Google/Chrome/User Data',True),
    'msedge': ('Microsoft Edge','Microsoft/Edge/Application/msedge.exe','Microsoft/Edge/User Data',True),
    'brave': ('Brave','BraveSoftware/Brave-Browser/Application/brave.exe','BraveSoftware/Brave-Browser/User Data',False),
    'chromium': ('Chromium','Chromium/Application/chrome.exe','Chromium/User Data',False),
    'firefox': ('Mozilla Firefox','Mozilla Firefox/firefox.exe',None,False),
    'opera': ('Opera','Programs/Opera/launcher.exe',None,False),
    'opera-gx': ('Opera GX','Programs/Opera GX/launcher.exe',None,False),
    'vivaldi': ('Vivaldi','Vivaldi/Application/vivaldi.exe',None,False),
}


def registered_browsers():
    if os.name!='nt':return []
    import winreg
    found=[]
    for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_64KEY,winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(hive,'SOFTWARE/Clients/StartMenuInternet'.replace('/','\\'),0,winreg.KEY_READ|view) as root:
                    for n in range(winreg.QueryInfoKey(root)[0]):
                        try:
                            key=winreg.EnumKey(root,n)
                            with winreg.OpenKey(root,key) as child:name=winreg.QueryValue(child,None)
                            with winreg.OpenKey(root,key+'/shell/open/command'.replace('/','\\')) as command:
                                value=winreg.QueryValue(command,None)
                            match=re.match(r'^\s*(?:"([^"]+\.exe)"|(.+?\.exe)(?:\s|$))',value,re.I)
                            if match:found.append((name,os.path.expandvars(match[1] or match[2])))
                        except OSError:continue
            except OSError:continue
    return found


def discover(*, env=None, registry_entries=None):
    env={k.upper():v for k,v in (os.environ if env is None else env).items()}
    local=Path(env.get('LOCALAPPDATA',''))
    result={}
    for key,(name,relative,data,supported) in CATALOG.items():
        for location in ('PROGRAMFILES','PROGRAMFILES(X86)','LOCALAPPDATA'):
            if not env.get(location):continue
            candidate=Path(env[location])/relative
            if candidate.is_file():
                result[key]={'id':key,'name':name,'executable':str(candidate.resolve()),
                             'user_data':str(local/data) if data and env.get('LOCALAPPDATA') else None,
                             'supported':supported,'reason':None if supported else 'Detected; the pinned existing-session extension transport supports Chrome and Edge only.'}
                break
    known={'chrome.exe':'chrome','msedge.exe':'msedge','brave.exe':'brave','firefox.exe':'firefox','vivaldi.exe':'vivaldi','opera.exe':'opera'}
    for name,exe in (registered_browsers() if registry_entries is None else registry_entries):
        path=Path(exe)
        if not path.is_file():continue
        key=known.get(path.name.lower())
        lower=str(path).lower()
        if key=='chrome' and any(x in lower for x in ('chrome beta','chrome dev','chrome sxs','chromium')):key=None
        if key=='msedge' and any(x in lower for x in ('edge beta','edge dev','edge sxs','edge canary')):key=None
        if not key:key='other-'+re.sub(r'[^a-z0-9]+','-',str(name).lower()).strip('-')
        if key in result:continue
        spec=CATALOG.get(key)
        supported=bool(spec and spec[3])
        result[key]={'id':key,'name':str(name),'executable':str(path.resolve()),
                     'user_data':str(local/spec[2]) if spec and spec[2] and env.get('LOCALAPPDATA') else None,
                     'supported':supported,'reason':None if supported else 'Detected; no verified existing-session extension transport in this release. Choose Chrome or Edge.'}
    return sorted(result.values(),key=lambda x:(not x['supported'],x['name'].lower()))


def profiles(browser):
    if not browser.get('supported') or not browser.get('user_data'):return []
    file=Path(browser['user_data'])/'Local State'
    if not file.exists():return []
    try:values=json.loads(file.read_text(encoding='utf-8')).get('profile',{}).get('info_cache',{})
    except (OSError,ValueError):raise RuntimeError('Could not read browser profile labels; close its settings page and retry. Do not reset the browser.') from None
    return [{'directory':key,'name':value.get('name',key)} for key,value in values.items()
            if (key=='Default' or re.fullmatch(r'Profile \d+',key)) and isinstance(value,dict)]
