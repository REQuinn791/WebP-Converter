import sys
from pathlib import Path
import PyInstaller.__main__
root=Path(__file__).resolve().parent
args=[str(root/'converter.py'),'--name','WebP Converter','--windowed','--noconfirm','--clean','--collect-all','tkinterdnd2','--collect-all','rawpy','--collect-all','pillow_heif','--distpath',str(root/'dist'),'--workpath',str(root/'build'),'--specpath',str(root)]
if sys.platform=='win32': args+=['--onefile']
elif sys.platform=='darwin': args+=['--onedir','--osx-bundle-identifier','com.webpconverter.desktop']
else: raise SystemExit('Build on Windows or macOS.')
PyInstaller.__main__.run(args)
