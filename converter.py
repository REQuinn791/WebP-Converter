import io
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageOps

RAW = {'.raw','.cr2','.cr3','.nef','.arw','.dng','.raf','.rw2','.orf','.pef','.srw'}
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass

def load_image(path):
    if Path(path).suffix.lower() in RAW:
        import rawpy
        with rawpy.imread(str(path)) as raw:
            return Image.fromarray(raw.postprocess(use_camera_wb=True))
    with Image.open(path) as source:
        im = ImageOps.exif_transpose(source)
        return im.convert('RGBA' if 'A' in im.getbands() or 'transparency' in im.info else 'RGB')

def compress(im, limit, axis="width", pixels=2048):
    if not 0 < limit <= 25_000_000:
        raise ValueError("Maximum size must be greater than 0 and no more than 25 MB.")
    if axis not in ("width", "height") or pixels < 1:
        raise ValueError("Invalid dimension limit")
    scale = min(1, pixels / (im.width if axis == "width" else im.height), 16383 / max(im.size))
    if scale < 1:
        im = im.resize(tuple(max(1, round(v * scale)) for v in im.size), Image.Resampling.LANCZOS)
    while True:
        best = None
        for quality in range(95, 4, -5):
            buf = io.BytesIO()
            im.save(buf, 'WEBP', quality=quality, method=4)
            data = buf.getvalue()
            if len(data) <= limit:
                best = data
                break
        if best is not None:
            return best, im.size, quality
        w,h = im.size
        if w == h == 1:
            raise ValueError('Target size is too small for a WebP image.')
        im = im.resize((max(1,int(w*.8)),max(1,int(h*.8))),Image.Resampling.LANCZOS)

import queue

EXT = RAW | {'.jpg','.jpeg','.png','.tif','.tiff','.bmp','.heic','.heif','.webp','.gif'}

def save_unique(folder, stem, data):
    n = 0
    while True:
        p = folder / (stem + (f'_{n}' if n else '') + '.webp')
        try:
            with p.open('xb') as f:
                f.write(data)
            return p
        except FileExistsError:
            n += 1

class App:
    def __init__(self, root):
        self.root = root
        root.title('WebP Image Converter 1.3')
        root.geometry('740x680')
        self.paths = []
        self.busy = False
        self.events = queue.Queue()
        self.mode = tk.StringVar(value='Default width (2048 px)')
        self.pixels = tk.StringVar(value='2048')
        self.target = tk.StringVar(value='25')
        self.custom = tk.StringVar(value='2')
        self.status = tk.StringVar(value='Add images to begin.')
        f = ttk.Frame(root,padding=18); f.pack(fill='both',expand=True)
        ttk.Label(f,text='WebP Image Converter',font=('TkDefaultFont',19,'bold')).pack(anchor='w')
        r=ttk.Frame(f); r.pack(fill='x',pady=8)
        for label,cmd in [('Add files',self.browse),('Add folder',self.folder),('Remove selected',self.remove),('Clear',self.clear)]:
            ttk.Button(r,text=label,command=cmd).pack(side='left',padx=3)
        self.list = tk.Listbox(f,selectmode='extended',height=8); self.list.pack(fill='both',expand=True)
        if hasattr(root,'drop_target_register'):
            from tkinterdnd2 import DND_FILES
            self.list.drop_target_register(DND_FILES)
            self.list.dnd_bind('<<Drop>>',lambda e:self.add(root.tk.splitlist(e.data)))
        ttk.Label(f,text='Maximum dimensions').pack(anchor='w',pady=(12,3))
        r=ttk.Frame(f); r.pack(fill='x')
        self.combo=ttk.Combobox(r,textvariable=self.mode,values=['Default width (2048 px)','Custom maximum width','Custom maximum height'],state='readonly',width=29); self.combo.pack(side='left')
        self.entry=ttk.Entry(r,textvariable=self.pixels,width=9,state='disabled'); self.entry.pack(side='left',padx=8)
        ttk.Label(r,text='px').pack(side='left')
        self.combo.bind('<<ComboboxSelected>>',lambda e:self.entry.configure(state='disabled' if self.mode.get().startswith('Default') else 'normal'))
        ttk.Label(f,text='Maximum file size per image').pack(anchor='w',pady=(12,3))
        r=ttk.Frame(f); r.pack(fill='x')
        for v in ('1','5','10','25','custom'):
            ttk.Radiobutton(r,text=v+' MB' if v!='custom' else 'Custom MB',variable=self.target,value=v).pack(side='left')
        ttk.Entry(r,textvariable=self.custom,width=7).pack(side='left')
        self.button=ttk.Button(f,text='Choose output folder and convert all',command=self.start); self.button.pack(fill='x',pady=12)
        self.progress=ttk.Progressbar(f); self.progress.pack(fill='x')
        ttk.Label(f,textvariable=self.status).pack(anchor='w')
        self.log=tk.Text(f,height=7,wrap='word',state='disabled'); self.log.pack(fill='both',expand=True)
        root.after(100,self.poll)
    def add(self, items):
        if self.busy:return
        for item in items:
            p=Path(item)
            candidates=sorted(p.iterdir()) if p.is_dir() else [p]
            for q in candidates:
                if q.is_file() and q.suffix.lower() in EXT and q.resolve() not in self.paths:
                    self.paths.append(q.resolve()); self.list.insert('end',str(q.resolve()))
        self.status.set(f'{len(self.paths)} images queued')
    def browse(self): self.add(filedialog.askopenfilenames())
    def folder(self):
        p=filedialog.askdirectory()
        if p:self.add([p])
    def remove(self):
        if self.busy:return
        for i in reversed(self.list.curselection()):
            self.list.delete(i); del self.paths[i]
        self.status.set(f'{len(self.paths)} images queued')
    def clear(self):
        if not self.busy:self.list.delete(0,'end'); self.paths.clear(); self.status.set('No images queued')
    def start(self):
        try:
            if not self.paths:raise ValueError('Add images first.')
            mode=self.mode.get(); axis='height' if mode.endswith('height') else 'width'
            pixels=2048 if mode.startswith('Default') else int(self.pixels.get())
            if pixels<1:raise ValueError('Enter a positive pixel limit.')
            mb=float(self.custom.get() if self.target.get()=='custom' else self.target.get())
            if not 0<mb<=25 or int(mb*1000000)<1:raise ValueError('Enter a size greater than zero and up to 25 MB.')
        except ValueError as e:messagebox.showerror('Invalid settings',str(e));return
        folder=filedialog.askdirectory(title='Choose output folder')
        if not folder:return
        paths=list(self.paths); self.busy=True; self.button.configure(state='disabled'); self.progress.configure(maximum=len(paths),value=0)
        def work():
            ok=0
            for i,p in enumerate(paths,1):
                try:
                    data,size,q=compress(load_image(p),int(mb*1000000),axis,pixels)
                    dest=save_unique(Path(folder),p.stem,data); ok+=1
                    msg=f'{p.name} -> {dest.name}: {size[0]} x {size[1]}, {len(data)/1000000:.4f} MB'
                except Exception as e:msg=f'FAILED {p.name}: {e}'
                self.events.put(('progress',i,msg))
            self.events.put(('done',ok,f'Finished: {ok}/{len(paths)} converted; {len(paths)-ok} failed.'))
        threading.Thread(target=work,daemon=True).start()
    def poll(self):
        while True:
            try:kind,n,msg=self.events.get_nowait()
            except queue.Empty:break
            self.log.configure(state='normal'); self.log.insert('end',msg+'\n'); self.log.see('end'); self.log.configure(state='disabled')
            if kind=='progress':self.progress.configure(value=n); self.status.set(f'Processed {n}/{len(self.paths)}')
            else:self.busy=False; self.button.configure(state='normal'); self.status.set(msg)
        self.root.after(100,self.poll)

if __name__=='__main__':
    try:
        from tkinterdnd2 import TkinterDnD
        root=TkinterDnD.Tk()
    except (ImportError,tk.TclError):root=tk.Tk()
    App(root);root.mainloop()
