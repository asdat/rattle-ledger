"""Recompile broken kernels in isolated directories. Require a real counterexample."""
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cases = [
    ('ledger','buyer - amount','buyer','conservation'),
    ('ledger','id <= last','id < last','replay'),
    ('ledger','amount <= gross - refunded','amount <= gross','refund_limit'),
    ('ledger','reference == payment','reference > 0','admission'),
]


def run(app, old, new, prop):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)
        (path/'build').mkdir()
        for name in ('ledger',):
            src = Path(name,'src/lib.rt')
            text = (root/src).read_text()
            if name == app:
                if text.count(old)!=1:
                    raise ValueError(old)
                text = text.replace(old,new)
            (path/src).parent.mkdir(parents=True)
            (path/src).write_text(text)
            rust = path/'build'/f'{name}.rs'
            rust.write_text('\n'.join(line for line in text.splitlines()
                                      if not line.startswith(('#[total]', '    ensures '))))
            subprocess.run(['rustc','--crate-type=lib','--edition=2024','-C','overflow-checks=yes',
                            '--emit=mir',str(rust),'-o',f'build/{name}.mir'],cwd=d,check=True)
        result = subprocess.run([sys.executable,str(root/'proof/verify.py'),app,prop],
                                cwd=d,text=True,capture_output=True)
        if result.returncode!=1 or not result.stderr.startswith(f'{app}/{prop}: sat '):
            raise RuntimeError(result.stdout+result.stderr)
        print(f'caught {app}/{prop}: {old} -> {new}')


for case in cases:
    run(*case)
