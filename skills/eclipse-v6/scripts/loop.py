#!/usr/bin/env python3
"""Eclipse v6 | local, explicit evidence and opt-in Codex command hooks. POSIX, Python 3.9+."""
import argparse, contextlib, fcntl, hashlib, json, os, re, stat, sys, tempfile
from pathlib import Path

PASS, FAIL, WAIT = 'pass','fail','unknown'
TERM = {'verified','needs_input','infeasible','unverified'}
def require(condition, reason):
    if not condition: raise ValueError(reason)
def ident(k):
    require(isinstance(k,str) and re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,94}',k),'invalid id')
    return k
def digest(b):
    return hashlib.sha256(b).hexdigest()
def semantic_revision(f):
    def pairs(xs):
        obj=dict(xs)
        if len(obj)!=len(xs):raise ValueError('duplicate key')
        return obj
    def reject(s):raise ValueError('non-finite')
    # Preserve exact number spellings, normalize only JSON layout and object key order.
    class Num(str):pass
    def canonical(v):
        if isinstance(v,Num):return 'n'+str(v)
        if type(v) is list:return '['+','.join(map(canonical,v))+']'
        if type(v) is dict:
            return '{'+','.join(json.dumps(k)+':'+canonical(v[k]) for k in sorted(v))+'}'
        return json.dumps(v)
    value=json.loads(f.read_text(encoding='utf-8'),object_pairs_hook=pairs,parse_constant=reject,parse_float=Num,parse_int=Num)
    return 'json:'+digest(canonical(value).encode())
def ancestors(nodes,roots):
    todo=list(roots)
    seen=set()
    while todo:
        k=todo.pop()
        if k not in seen:
            seen.add(k);todo.extend(nodes.get(k,{}).get('deps',[]))
    return seen
def guard_roots(s,scope):
    return sorted({g['gate'] for g in s['guards'].values() if g['scope']==scope})
def target_inputs(s):
    return ancestors(s['nodes'],s['goals']+guard_roots(s,s['scope']))
def version(root, name):
    f=(root/name).resolve()
    require(f.is_relative_to(root) and not f.is_relative_to(root/'.loop-v6'),'source outside allowed tree')
    if not f.is_file():return None
    if f.suffix.lower()=='.json' and f.stat().st_size<=1048576:
        try:return semantic_revision(f)
        except (ValueError,RecursionError):pass
    h=hashlib.sha256()
    with f.open('rb') as r:
        for chunk in iter(lambda:r.read(131072),b''): h.update(chunk)
    return h.hexdigest()
JSON_EVIDENCE=True
def observe(root,name,pointer,expected):
    """Read only the addressed value for comparison. Persist its locator and expected digest."""
    def strict(pairs):
        obj=dict(pairs)
        if len(obj)!=len(pairs):raise ValueError('duplicate field')
        return obj
    def invalid(_):raise ValueError('non-finite')
    def key(v):
        return digest(json.dumps(v,allow_nan=False,sort_keys=True,separators=(',',':')).encode())
    def decimal(text):
        from decimal import Decimal
        value=float(text)
        if Decimal(str(value))!=Decimal(text):raise ValueError('precision loss')
        return value
    require(isinstance(pointer,str) and pointer.startswith('/') and len(pointer)<=300,'invalid pointer')
    try:
        rev=version(root,name)
        if not rev or (root/name).stat().st_size>1048576:return WAIT,rev
        v=json.loads((root/name).read_text(encoding='utf-8'),object_pairs_hook=strict,parse_constant=invalid,parse_float=decimal)
        for part in pointer[1:].split('/'):
            if re.search(r'~(?![01])',part):return WAIT,rev
            part=part.replace('~1','/').replace('~0','~')
            if type(v) is list and re.fullmatch('0|[1-9][0-9]*',part):v=v[int(part)]
            elif type(v) is dict:v=v[part]
            else:return WAIT,rev
        if version(root,name)!=rev:return WAIT,None
        return (PASS if key(v)==expected else FAIL),rev
    except (OSError,ValueError,IndexError,KeyError,RuntimeError,TypeError):
        return WAIT,None
def blank(goals):
    require(goals and len(set(goals))==len(goals),'unique goals required')
    return dict(schema=2,scope=1,retained={},active=True,status='open',goals=[ident(x) for x in goals],
                nodes={},guards={},retry=0,wake=False,calls={},history=[],requests=0)

def begin_task(s,goals):
    """Keep the session registry and just the evidence reachable from its gates."""
    task=blank(goals)
    if s:
        require(not s['active'] or consistent(s),'active task exists, resume or close it first')
        scope=s['scope']
        task.update(scope=scope+1,retained=s['retained'],guards=s['guards'],calls=s['calls'])
        roots=guard_roots(s,scope)
        if roots:
            keep=ancestors(s['nodes'],roots)
            task['retained'][str(scope)]={k:s['nodes'][k] for k in keep if k in s['nodes']}
    s.clear()
    s.update(task)

def evidence(s,scope):
    """A retained scope shares its nodes, never the active task's goals or status."""
    if scope==s['scope']:return s
    require(str(scope) in s['retained'],'unknown guard scope')
    view=blank(guard_roots(s,scope))
    view['nodes']=s['retained'][str(scope)]
    validate(view)
    return view

def upgrade(s):
    if s.get('schema')==1:
        s.update(schema=2,scope=1,retained={})
        for g in s['guards'].values():g['scope']=1
        s.pop('reminded',None)

class GuardUnavailable(ValueError):
    """The command is registered but its check or reservation could not finish."""

def save(path,s,old):
    validate(s)
    payload=json.dumps(s,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
    if payload==old:return
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as out:out.write(payload)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

@contextlib.contextmanager
def locked(root,sid,create=False,event=None):
    """Atomic replacement under per-thread lock. Never follow ledger symlinks."""
    ident(sid)
    d=root/'.loop-v6'
    require(not d.is_symlink(),'symlink in state directory')
    path=d/(sid+'.json')
    if not create and not path.exists():
        yield None; return
    d.mkdir(mode=0o700,exist_ok=True)
    require(d.is_dir() and not d.is_symlink() and not path.is_symlink(),'unsafe ledger path')
    try:
        with (d/'.gitignore').open('x') as out:out.write('*\n')
    except FileExistsError:pass
    fd=os.open(str(d/(sid+'.lock')),os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'r+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        old=path.read_bytes() if path.exists() else None
        s=json.loads(old) if old is not None else {}
        try:
            if old is not None:
                upgrade(s)
                validate(s)
            yield s
            save(path,s,old)
        except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError,RuntimeError) as err:
            if (event and event['hook_event_name']=='PreToolUse' and isinstance(s,dict)
                    and isinstance(s.get('guards'),dict) and guarded_command(s,event) is not None):
                raise GuardUnavailable from err
            raise

def validate(s):
    require(type(s) is dict and s.get('schema')==2 and s['status'] in TERM|{'open'},'invalid ledger')
    require(type(s['scope']) is int and s['scope']>0 and isinstance(s['retained'],dict),'invalid session')
    require(type(s['active']) is bool and type(s['retry']) is int and s['retry'] in (0,1),'bad state')
    require(isinstance(s['goals'],list) and s['goals'] and isinstance(s['nodes'],dict),'invalid goals')
    for k in s['goals']: ident(k)
    for k,n in s['nodes'].items():
        ident(k)
        require(n['op'] in ('fact','all','any') and n['state'] in (PASS,FAIL,WAIT),'invalid node')
        require(type(n['deps']) is list and (n['op']=='fact' or n['deps']),'missing dependencies')
        for d in n['deps']:ident(d)
        if n['op']=='fact' and n['state']!=WAIT:ident(n['proof'])
    for key,g in s['guards'].items():
        require(re.fullmatch('[0-9a-f]{64}',key) and type(g['once']) is bool and
                type(g['used']) is bool,'invalid command guard')
        scope=g['scope']
        require(type(scope) is int and 0<scope<=s['scope'],'invalid guard scope')
        graph=s['nodes'] if scope==s['scope'] else s['retained'].get(str(scope))
        require(isinstance(graph,dict) and ident(g['gate']) in graph,'missing guard evidence')
    require(len(s['nodes'])<=4096,'too many tracked nodes')
    topology(s['nodes'])
    for n in s['nodes'].values():
        v=[val(s['nodes'],d) for d in n['deps']]
        if n['op']!='fact':require(n['state']==combine(n['op'],v),'invalid derived state')
        elif n['state']!=WAIT:require(all(x==PASS for x in v),'invalid fact dependencies')
def topology(nodes):
    rev={};incoming={}
    for k,n in nodes.items():
        deps=set(n['deps'])
        incoming[k]=len(deps.intersection(nodes))
        for d in deps:rev.setdefault(d,set()).add(k)
    order=[k for k in incoming if not incoming[k]]
    for k in order:
        for child in sorted(rev.get(k,())):
            incoming[child]-=1
            if incoming[child]==0:order.append(child)
    require(len(order)==len(nodes),'cycle in dependencies')
    return order,rev
def val(nodes,k):return nodes.get(k,{}).get('state',WAIT)
def combine(op,values):
    decisive=FAIL if op=='all' else PASS
    if decisive in values:return decisive
    if WAIT in values:return WAIT
    return PASS if op=='all' else FAIL
def refresh(s,root,edit=None):
    """Propagate invalidations downstream. Re-evaluate only dirty predicates."""
    nodes=s['nodes'];dirty=set()
    if edit:
        k,node=edit
        if nodes.get(k)!=node:
            nodes[k]=node; dirty.add(k)
    order,rev=topology(nodes)
    scope=target_inputs(s)
    cache={}
    for k,n in nodes.items():
        if not n.get('source') or n['state']==WAIT:continue
        if k not in scope and not edit:
            n['deferred']=True
            continue
        n.pop('deferred',None)
        path=n['source']
        if path not in cache:
            try:cache[path]=version(root,path)
            except (OSError,ValueError,RuntimeError):cache[path]=None
        if cache[path]!=n['revision']:
            dirty.add(k)
            if n.get('pointer') and not n['deps']:
                flag,file_rev=observe(root,n['source'],n['pointer'],n['expected'])
                n.update(state=flag,revision=file_rev)
            else:n.update(state=WAIT,proof='source.changed')
    for k in order:
        if k not in dirty:continue
        n=nodes[k]
        values=[val(nodes,d) for d in n['deps']]
        if n['op']!='fact':n['state']=combine(n['op'],values)
        elif n['deps'] and (not edit or k!=edit[0] or any(v!=PASS for v in values)):
            n.update(state=WAIT,proof='recheck')
        dirty.update(rev.get(k,()))
    if dirty:
        s['status']='open'
        s.pop('reason',None)
        s['history']=(s['history']+[sorted(dirty)])[-12:]
    return sorted(dirty.intersection(target_inputs(s)))
def summary(s):
    nodes=s['nodes'];todo=list(s['goals']);seen=set();causes=[]
    while todo:
        k=todo.pop()
        if k in seen:continue
        seen.add(k)
        n=nodes.get(k)
        if val(nodes,k)==PASS:continue
        if not n or n['op']=='fact':
            causes.append([k,val(nodes,k)])
        if n:
            # At an ALL failure or ANY unknown, show only the inputs responsible.
            if n['op']=='fact':todo.extend(n['deps'])
            else:todo.extend(d for d in n['deps'] if val(nodes,d)==n['state'])
    return {'status':s['status'],'goals':{k:val(nodes,k) for k in s['goals']},'issues':causes}
def coverage(s):
    """Trace each required result to leaf evidence, retaining unresolved alternatives."""
    rows={}
    for goal in s['goals']:
        todo=[goal];seen=set();leaves=[]
        while todo:
            k=todo.pop()
            if k in seen:continue
            seen.add(k);n=s['nodes'].get(k)
            if not n:
                leaves.append([k,WAIT,'missing']);continue
            if n['op']=='fact':
                leaves.append([k,n['state'],n['proof'] if n['state']!=WAIT else 'unverified'])
            todo.extend(n['deps'])
        rows[goal]={'op':s['nodes'].get(goal,{}).get('op','missing'),'evidence':leaves}
    return rows
def consistent(s):
    v=list(summary(s)['goals'].values());a=s['status']
    if a=='verified':return all(x==PASS for x in v)
    if a=='infeasible':return all(x==FAIL for x in v) and bool(s.get('reason'))
    if a=='needs_input':return WAIT in v and bool(s.get('reason'))
    return a=='unverified' and bool(s.get('reason'))
def signature(cmd):return digest(cmd.encode())
def apply(s,root,a):
    if a.scope is not None:
        require(a.action in ('show','coverage','fact'),'scope supports show, coverage and fact only')
    if a.action=='guards':
        selected=signature(a.command) if a.command is not None else None
        rows=[]
        refreshed={}
        for key,g in s['guards'].items():
            if selected is not None and key!=selected:continue
            scope=g['scope']
            if scope not in refreshed:
                refreshed[scope]=evidence(s,scope)
                refresh(refreshed[scope],root)
            row=dict(g,state=val(refreshed[scope]['nodes'],g['gate']),retained=scope!=s['scope'])
            if key in s['calls']:row['exit']=s['calls'][key]['exit']
            rows.append(row)
        return {'guards':rows}
    if a.scope is None:return task_action(s,root,a)
    require(a.scope!=s['scope'],'use the current task directly, resume if inactive')
    view=evidence(s,a.scope)
    if a.action=='fact':
        require(a.id in target_inputs(view),'fact is outside this guard scope')
        previous=view['nodes'].get(a.id)
        require(not previous or previous['op']=='fact','cannot replace a retained link')
    result=task_action(view,root,a)
    if a.action=='fact' and previous:
        updated=view['nodes'][a.id]
        for field in ('deps','source','pointer','expected'):
            if field in previous:
                require(updated.get(field)==previous[field],'preserve the original '+field)
    validate(view)
    if a.action!='coverage':
        result.pop('status',None)
        result['scope']=a.scope
    return result

def task_action(s,root,a):
    mode=a.action
    if mode=='begin':
        begin_task(s,a.goals)
    elif mode=='resume':
        s.pop('light_turn',None)
        s.update(active=True,status='open',retry=0,wake=True)
    elif mode=='coverage':
        refresh(s,root)
        return coverage(s)
    elif mode!='show':require(s['active'],'inactive task, use resume')
    changes=refresh(s,root)
    if mode=='fact':
        name=ident(a.id);dep=[ident(k) for k in a.after]
        proof=ident(a.proof)
        require(a.state==WAIT or all(val(s['nodes'],k)==PASS for k in dep),'prerequisite not ready')
        n=dict(op='fact',state=a.state,proof=proof,deps=dep)
        if a.source:
            require(not Path(a.source).is_absolute(),'use project-relative source')
            rev=version(root,a.source)
            require(rev is not None or a.state==WAIT,'source unavailable')
            n.update(source=a.source,revision=rev)
        if a.pointer is not None or a.expect_json is not None:
            require(a.source and a.pointer and a.expect_json is not None,'source pointer and expectation required')
            def exact(text):
                from decimal import Decimal
                out=float(text)
                require(Decimal(str(out))==Decimal(text),'precision loss')
                return out
            expected=digest(json.dumps(json.loads(a.expect_json,parse_float=exact),sort_keys=True,allow_nan=False,separators=(',',':')).encode())
            actual,rev=observe(root,a.source,a.pointer,expected)
            require(a.state==actual,'evidence mismatch')
            n.update(revision=rev,pointer=a.pointer,expected=expected)
        changes+=refresh(s,root,(name,n))
    if mode=='link':
        name=ident(a.id);dep=list(dict.fromkeys(ident(k) for k in a.inputs))
        n=dict(op=a.op,state=combine(a.op,[val(s['nodes'],x) for x in dep]),deps=dep)
        changes+=refresh(s,root,(name,n))
    if mode=='guard':
        gate=ident(a.id)
        require(gate in s['nodes'],'register gate first')
        sig=signature(a.command)
        g=dict(scope=s['scope'],gate=gate,once=a.once,used=False)
        prev=s['guards'].get(sig)
        if prev:
            require(prev['scope']==s['scope'],'command already protected in scope '+str(prev['scope']))
            require((gate,a.once)==(prev['gate'],prev['once']),'duplicate guard')
        else:s['guards'][sig]=g
    if mode=='close':
        s['status']=a.status
        if a.reason:s['reason']=ident(a.reason)
        require(consistent(s),'conclusion not supported by registered goals')
    r=summary(s)
    if changes:r['changed']=sorted(set(changes))
    return r

def context(event,message):
    return {'hookSpecificOutput':{'hookEventName':event,'additionalContext':message}}
def deny(reason):
    return {'hookSpecificOutput':{'hookEventName':'PreToolUse','permissionDecision':'deny','permissionDecisionReason':reason}}
def brief(s,force=False):
    v=summary(s)
    current={'goals':v['goals'],'issues':dict(v['issues'])}
    previous=s.get('snapshot')
    if force or s['wake'] or not previous:
        s['snapshot']=current
        change=current
        mode='base'
    else:
        mode='delta'
        change={part:{k:now.get(k) for k in sorted(set(now)|set(previous[part]))
                      if now.get(k)!=previous[part].get(k)} for part,now in current.items()}
    msg={'g':dict(list(change['goals'].items())[:5]),'i':dict(list(change['issues'].items())[:4])}
    if len(change['goals'])>5 or len(change['issues'])>4:msg['more']='show'
    return mode+' '+json.dumps(msg,separators=(',',':'))

MODE_PREFIX = re.compile(
    r'^\s*(?:(?:/prompts:|[/$@])eclipse-|(?:[$/@]?eclipse-v6\s+)?loop\s+)'
    r'(light|full)(?=\s|[.,:!?]|$)', re.I)

def requested_mode(prompt):
    match=MODE_PREFIX.match(prompt) if isinstance(prompt,str) else None
    return match[1].lower() if match else None

def guarded_command(s,e):
    if not s['guards'] or e['hook_event_name'] not in ('PreToolUse','PostToolUse'):
        return None
    if e.get('tool_name') not in ('Bash','exec_command','shell_command'):
        return None
    inp=e.get('tool_input')
    cmd=(inp.get('command') or inp.get('cmd')) if isinstance(inp,dict) else None
    if isinstance(cmd,str):
        key=signature(cmd)
        if key in s['guards']:return key

def check_command(s,graph,key,e):
    """Reserve attempts under the session lock, even if the original task has ended."""
    g=s['guards'][key]
    k=g['gate']
    if e['hook_event_name']=='PreToolUse':
        if g['once'] and g['used']:
            return deny('Eclipse v6 | attempt already reserved, verify prior outcome')
        state=val(graph['nodes'],k)
        if state!=PASS:
            hint='--scope '+str(g['scope'])+' show' if graph is not s else ('show' if s['active'] else 'resume, then show')
            return deny('Eclipse v6 | prerequisite '+k+' is '+state+'. Use '+hint+'.')
        g['used']=True
        return
    res=e.get('tool_response')
    code=res.get('exit_code') if isinstance(res,dict) else None
    s['calls'][key]={'gate':k,'scope':g['scope'],'exit':code if type(code)==int else None}
    if graph is s and type(code)==int and code!=0:
        s['status']='open'
        if s['active'] and not s.get('light_turn'):
            return context('PostToolUse','Eclipse v6 | command failed. Check the affected result before accepting it.')

def hook(root,e):
    kind=e['hook_event_name']
    mode=requested_mode(e.get('prompt','')) if kind=='UserPromptSubmit' else None
    if mode=='light':
        note='Eclipse Light: check inline for this turn.'
        with locked(root,e['session_id']) as old:
            if old and old['active']:
                old['light_turn']=True
                note+=' Leave the Full task pending.'
        return context(kind,note)
    if mode=='full':
        modes=[]
        p=e['prompt'].casefold()
        for pattern,label in (
            ('поправ|измен|исключ|исправ|amend|revis|override|exception','recheck affected links'),
            ('повтор|попыт|эффект|retry|timeout|resubmit','verify prior effect'),
            ('сжати|возобнов|продолж|resume|compact|recover','restore evidence')):
            if re.search(pattern,p):modes.append(label)
        focus=modes or ['check prerequisites']
        with locked(root,e['session_id']) as old:
            if not old or not old['active']:
                return context(kind,'Full: '+', '.join(focus))
            if old.pop('light_turn',False):old['wake']=True
            changed=refresh(old,root)
            last=old.get('routes',[])
            old['routes']=focus
            fresh=[a for a in focus if a not in last] if not old['wake'] else focus
            if old['wake'] or changed:
                fresh.append(brief(old))
                old['wake']=False
            if fresh:return context(kind,'Full: '+', '.join(fresh))
            return
    try:
        with locked(root,e['session_id'],event=e) as s:
            if not s:return
            key=guarded_command(s,e)
            if key is not None and s['guards'][key]['scope']!=s['scope']:
                graph=evidence(s,s['guards'][key]['scope'])
                refresh(graph,root)
                return check_command(s,graph,key,e)
            if s['active'] or key is not None:
                return task_event(s,root,e,key)
    except GuardUnavailable:
        return deny('Eclipse v6 | could not verify or save the command guard.')

def task_event(s,root,e,key):
    kind=e['hook_event_name']
    if kind=='UserPromptSubmit' and s.pop('light_turn',False):s['wake']=True
    # Light suppresses the Full completion retry, never a registered command guard.
    if s.get('light_turn'):
        if kind in ('PostModelRequest','Stop'):return
        if kind in ('PreToolUse','PostToolUse') and key is None:return
    if kind=='PostModelRequest':
        s['requests']+=1
        return
    if kind in ('PreCompact','PostCompact'):
        s['wake']=True
        return
    dirty=refresh(s,root)
    note=brief(s) if s['active'] and not s.get('light_turn') and kind in ('PreToolUse','PostToolUse','UserPromptSubmit') and (s['wake'] or dirty) else None
    if kind in ('PreToolUse','PostToolUse','UserPromptSubmit'):
        if key is not None:
            result=check_command(s,s,key,e)
            if result:return result
        if note and not s.get('light_turn'):
            s['wake']=False
            return context(kind,note)
    if kind=='Stop':
        if consistent(s):
            s['active']=False
            return
        if s['retry'] or e.get('stop_hook_active',False):
            s.update(active=False,status='unverified',reason='retry.limit')
            return {'systemMessage':'Eclipse v6 | Unverified. Stop.'}
        s['retry']=1
        return {'decision':'block','reason':brief(s,True)+' | Finish or correct the affected checks only. Close with the supported outcome, including needs_input or unverified when appropriate.'}
    if kind=='SessionEnd':
        s['active']=False

def parse():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root',default='.')
    cli.add_argument('--session',default=os.getenv('CODEX_THREAD_ID'))
    cli.add_argument('--scope',type=int,help='inspect or update retained guard evidence')
    sub=cli.add_subparsers(dest='action',required=True)
    for k in ('hook','show','resume','coverage'):sub.add_parser(k)
    sub.add_parser('guards').add_argument('command',nargs='?')
    sub.add_parser('begin').add_argument('goals',nargs='+')
    p=sub.add_parser('fact')
    p.add_argument('id');p.add_argument('state',choices=[PASS,FAIL,WAIT]);p.add_argument('proof')
    p.add_argument('--after',nargs='+',default=[]);p.add_argument('--source')
    p.add_argument('--pointer');p.add_argument('--expect-json')
    p=sub.add_parser('link')
    p.add_argument('id');p.add_argument('op',choices=['any','all']);p.add_argument('inputs',nargs='+')
    p=sub.add_parser('guard')
    p.add_argument('id');p.add_argument('command');p.add_argument('--once',action='store_true')
    p=sub.add_parser('close')
    p.add_argument('status',choices=sorted(TERM));p.add_argument('reason',nargs='?')
    return cli.parse_args()
def main():
    a=parse();root=Path(a.root).resolve()
    try:
        if a.action=='hook':
            event=json.load(sys.stdin)
            r=hook(root,event)
        else:
            require(a.session,'set --session or CODEX_THREAD_ID')
            with locked(root,a.session,a.action=='begin') as s:
                require(s is not None,'no task here')
                r=apply(s,root,a)
        if r is not None:print(json.dumps(r,ensure_ascii=False,separators=(',',':')))
        return 0
    except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError,RuntimeError) as err:
        if a.action=='hook':
            print(json.dumps({'systemMessage':'Eclipse v6 | invalid or unreadable local state. Verification is unavailable.'}))
            return 0
        print('Eclipse v6:',err,file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
