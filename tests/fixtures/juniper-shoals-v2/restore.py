"""Restore the Juniper Shoals test fixture from a checkout. No network access required."""
from pathlib import Path
import argparse,hashlib,shutil,subprocess,sys,tempfile,zipfile

HERE=Path(__file__).resolve().parent
DIGEST='56d7698ee9d81f0d29b3bf3620bf8373587cd13b56de70bfd978ce4ac7a2cc1a'
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=HERE/'agency')
    parser.add_argument('--csv-only',action='store_true',help='Skip building SQLite')
    parser.add_argument('--verify-only',action='store_true',help='Only verify the archive')
    args=parser.parse_args()
    target=args.output.resolve()
    if target.exists() and not args.verify_only:
        parser.error(f'{target} exists. Select a new directory using --output.')
    with tempfile.TemporaryDirectory() as tmp:
        archive=Path(tmp)/'agency.zip'
        sha=hashlib.sha256()
        with archive.open('wb') as out:
            for idx in range(29):
                part=HERE/'parts'/f'data.{idx:03d}'
                data=part.read_bytes()
                sha.update(data)
                out.write(data)
        if sha.hexdigest()!=DIGEST:
            raise SystemExit('Archive mismatch. Check that all 29 parts are from the same checkout.')
        print('Verified agency archive',DIGEST,flush=True)
        if args.verify_only:return
        target.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as folder:
            root=Path(folder)/'agency'
            with zipfile.ZipFile(archive) as z:
                z.extractall(folder)
            if not args.csv_only:
                subprocess.run([sys.executable,str(root/'build_database.py')],check=True)
            if target.exists():raise FileExistsError(target)
            root.rename(target)
    print('Ready at',target if args.csv_only else target/'agency.sqlite')
if __name__=='__main__':main()
