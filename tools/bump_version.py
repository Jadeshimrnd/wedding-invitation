#!/usr/bin/env python3
"""Bump the site version for the GitHub Pages invitation + admin page.
Run before every deploy/commit:  python3 tools/bump_version.py [--push]
Writes version.json {"v": "<YYYYmmddHHMMSS KST>"} and embeds the same version in
index.html and rsvp-admin/index.html:
  - <meta name="app-version" content="...">
  - cache-busting ?v=<version> on local img/ orig/ fonts/ asset URLs
  - cache-control meta tags + auto-update script (added once)
--push: commit and push to origin main afterwards.
"""
import json, re, sys, subprocess, datetime, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = [("index.html", "version.json"), ("rsvp-admin/index.html", "../version.json")]

def kst_stamp():
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).strftime("%Y%m%d%H%M%S")

CACHE_META = ('<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">\n'
              '<meta http-equiv="Pragma" content="no-cache">\n'
              '<meta http-equiv="Expires" content="0">\n')

def updater_js(version_url):
    return '<script>\n/* auto-update: reload once when a newer version is published (Kakao in-app browser cache). Keeps the visible URL clean. */\n(function(){\n  var m=document.querySelector(\'meta[name="app-version"]\');if(!m||!window.fetch)return;\n  var CUR=m.getAttribute(\'content\'),KEY=\'yjhm-autoupdate\',busy=false;\n  function clean(){ // strip any ?v= from the address bar, keep other params and the hash\n    try{var u=new URL(location.href);if(u.searchParams.has(\'v\')){u.searchParams.delete(\'v\');var q=u.searchParams.toString();history.replaceState(history.state,\'\',u.pathname+(q?\'?\'+q:\'\')+u.hash)}}catch(e){}\n  }\n  function getMark(){try{return sessionStorage.getItem(KEY)}catch(e){return null}}\n  function setMark(v){try{if(v===null)sessionStorage.removeItem(KEY);else sessionStorage.setItem(KEY,v)}catch(e){}}\n  clean();\n  function docVersion(html){var x=/<meta name="app-version" content="([^"]*)">/.exec(html);return x?x[1]:null}\n  function fallback(nv){ // cache-busting query; stripped again on the next load by clean()\n    var page=location.pathname;\n    fetch(page+\'?v=\'+encodeURIComponent(nv),{cache:\'reload\'}).catch(function(){}).then(function(){\n      var u=new URL(location.href);u.searchParams.set(\'v\',nv);location.replace(u.toString());\n    });\n  }\n  function check(){\n    if(busy)return;busy=true;\n    fetch(\'' + version_url + '?t=\'+Date.now(),{cache:\'no-store\'}).then(function(r){return r.ok?r.json():null}).then(function(j){\n      if(!j||!j.v){busy=false;return}\n      var nv=String(j.v);\n      if(nv===CUR){busy=false;setMark(null);return}\n      var mark=CUR+\'>\'+nv,tried=getMark();\n      if(tried===mark+\'!\'){busy=false;return}        // already tried reload + fallback: never loop\n      if(tried===mark){setMark(mark+\'!\');fallback(nv);return}  // plain reload did not get the new page\n      setMark(mark);\n      // refresh this page in the HTTP cache without changing the URL, then reload\n      var page=location.pathname;\n      fetch(page+(page.indexOf(\'?\')<0?\'?\':\'&\')+\'_t=\'+Date.now(),{cache:\'reload\'}).catch(function(){}).then(function(){location.reload()});\n    }).catch(function(){busy=false});\n  }\n  check();\n  document.addEventListener(\'visibilitychange\',function(){if(document.visibilityState===\'visible\')check()});\n  window.addEventListener(\'pageshow\',function(e){if(e.persisted){clean();check()}});\n})();\n</script>\n'

ASSET_RE = re.compile(r'''((?:src|data-src|data-preview)=["']|url\(["']?)((?:\.\./)?(?:img|orig|fonts)/[^"')?\s]+)(\?[^"')\s]*)?''')

def process(path, version_url, v):
    p = os.path.join(ROOT, path)
    s = open(p, encoding="utf-8").read()
    if 'http-equiv="Cache-Control"' not in s:
        s = s.replace("<head>", "<head>\n" + CACHE_META.rstrip("\n"), 1)
    if 'name="app-version"' in s:
        s = re.sub(r'<meta name="app-version" content="[^"]*">', f'<meta name="app-version" content="{v}">', s)
    else:
        s = s.replace("<head>", f'<head>\n<meta name="app-version" content="{v}">', 1)
    s = ASSET_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}?v={v}", s)
    if "/* auto-update:" not in s:
        i = s.rindex("</body>")
        s = s[:i] + updater_js(version_url) + s[i:]
    open(p, "w", encoding="utf-8").write(s)

def main():
    v = sys.argv[sys.argv.index("--v") + 1] if "--v" in sys.argv else kst_stamp()
    for path, vurl in PAGES:
        process(path, vurl, v)
    json.dump({"v": v}, open(os.path.join(ROOT, "version.json"), "w"), ensure_ascii=False)
    open(os.path.join(ROOT, "version.json"), "a").write("\n")
    print("version", v)
    if "--push" in sys.argv:
        g = ["git", "-C", ROOT, "-c", "user.name=Jade Shim", "-c", "user.email=jadeshimrnd@users.noreply.github.com"]
        subprocess.run(g + ["add", "-A", "index.html", "rsvp-admin", "version.json", "tools"], check=True)
        subprocess.run(g + ["commit", "-m", f"Bump site version {v}"], check=True)
        subprocess.run(g + ["push", "origin", "main"], check=True)

if __name__ == "__main__":
    main()
