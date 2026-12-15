"""Fresh Lighthouse trials on unchanged RC1 or isolated opt-out of automatic route prefetch."""
import sys
from pathlib import Path
def main():
    variant=sys.argv[1];count=0
    if variant=="no-prefetch":
        for path in Path("src").rglob("*.tsx"):
            s=path.read_text()
            if 'from "next/link"' not in s:continue
            n=s.count("<Link ")
            if n:
                path.write_text(s.replace("<Link ","<Link prefetch={false} "));count+=n
        if count==0:raise SystemExit("No candidate changes")
    print("PREFETCH_VARIANT "+variant+" tags="+str(count))
if __name__=="__main__":main()
