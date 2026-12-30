"""Install without overwriting existing skills or hook settings. Python 3.9+, POSIX."""
import argparse,sys,os,json,shlex,shutil,tempfile
from pathlib import Path
NAME='loop-transformer-v6'
ROOT=Path(__file__).resolve().parents[1]
EVENTS=['UserPromptSubmit','PreToolUse','PostToolUse','PreCompact','PostCompact','PostModelRequest','Stop','SessionEnd']
def config(project,skill):
    cmd=shlex.join([str(Path(sys.executable).absolute()),'-I','-B',str(skill/'scripts/loop.py'),'--root',str(project),'hook'])
    return {'hooks':{ev:[{'hooks':[{'type':'command','command':cmd,'timeout':3}]}] for ev in EVENTS}}
def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--project',type=Path)
    mode.add_argument('--user',action='store_true')
    parser.add_argument('--hooks',action='store_true',help='create a project hook config or a separate merge candidate')
    args=parser.parse_args()
    if args.hooks and not args.project:parser.error('hooks require --project')
    if args.user:
        base=Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')/'skills'
    else:
        project=args.project.resolve(strict=True)
        if not project.is_dir():parser.error('not a folder')
        base=project/'.agents/skills'
        for p in (project/'.agents',base,project/'.codex'):
            if p.is_symlink():parser.error('project metadata is a symlink')
    src=ROOT/'core'/NAME
    base.mkdir(exist_ok=True,parents=True)
    dest=base/NAME
    if dest.exists() or dest.is_symlink():
        for f in src.rglob('*'):
            if f.is_file() and (not (dest/f.relative_to(src)).is_file() or f.read_bytes()!=(dest/f.relative_to(src)).read_bytes()):
                parser.error('existing skill differs, refusing overwrite')
        if dest.is_symlink():parser.error('symlink not supported')
    else:
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            shutil.copytree(src,Path(tmp)/NAME,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
            (Path(tmp)/NAME).rename(dest)
    print('Eclipse:',dest)
    if args.hooks:
        folder=project/'.codex';folder.mkdir(exist_ok=True)
        f=folder/'hooks.json'
        if f.exists() or f.is_symlink():
            print('Existing hooks preserved. Review and merge candidate manually.')
            f=folder/'hooks.loop-v6.candidate.json'
        with f.open('x') as out:json.dump(config(project,dest),out,indent=2,ensure_ascii=False)
        print('Hook definitions:',f,'Review with /hooks before use.')
if __name__=='__main__':main()
