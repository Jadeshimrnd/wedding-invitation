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
    return f'''<script>
/* auto-update: reload once when a newer version is published (Kakao in-app browser cache) */
(function(){{
  var m=document.querySelector('meta[name="app-version"]');if(!m||!window.fetch)return;
  var CUR=m.getAttribute('content'),KEY='yjhm-autoupdate',busy=false;
  function check(){{
    if(busy)return;busy=true;
    fetch('{version_url}?t='+Date.now(),{{cache:'no-store'}}).then(function(r){{return r.ok?r.json():null}}).then(function(j){{
      busy=false;if(!j||!j.v)return;var nv=String(j.v);
      if(nv===CUR){{try{{sessionStorage.removeItem(KEY)}}catch(e){{}}return}}
      var mark=CUR+'>'+nv;try{{if(sessionStorage.getItem(KEY)===mark)return;sessionStorage.setItem(KEY,mark)}}catch(e){{}}
      var u=new URL(location.href);u.searchParams.set('v',nv);location.replace(u.toString());
    }}).catch(function(){{busy=false}});
  }}
  check();
  document.addEventListener('visibilitychange',function(){{if(document.visibilityState==='visible')check()}});
  window.addEventListener('pageshow',function(e){{if(e.persisted)check()}});
}})();
</script>
'''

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
