from pathlib import Path
import re
src=Path('frontend/src')
def write(name,s):Path(name+'.md').write_text(s,encoding='utf8')
routes=re.findall(r'path: "(.*?)", label: "(.*?)".*?perms: \[(.*?)\], element: <(\w+)',(src/'App.tsx').read_text(encoding='utf8'))
files=list(src.rglob('*.tsx'))
write('FRONTEND_ROUTE_MATRIX','# Staff routes\n\nAny listed permission grants navigation. All staff routes require login.\n\n|Path|Page|Permission|Component|\n|---|---|---|---|\n'+'\n'.join(f'|{p}|{n}|{a or "Authenticated"}|{c}|' for p,n,a,c in routes)+'\n\nPublic test host /widget-demo.html embeds widget.js.\n\n## API inventory by router (relative to /api/v1 except webhooks and sockets)\n'+''.join('\n### '+f.stem+'\n'+'\n'.join('- '+x for x in re.findall(r'^@\w+\.(?:get|post|delete|put|patch|websocket)\(.*',f.read_text(encoding='utf8'),re.M))+'\n' for f in Path('backend/app/api/routes').glob('*.py') if f.stem!='__init__'))
write('COMPONENT_INVENTORY','# React components by source\n\n'+''.join('- '+str(f.relative_to(src))+' — '+', '.join(re.findall(r'^(?:export )?(?:default )?(?:function|const|class) ([A-Z]\w*)',f.read_text(encoding='utf8'),re.M))+'\n' for f in files))
