#!/usr/bin/env python3
"""Reel MFG v3 « 3 lieux à voir à Marrakech » : calques de texte (Pillow) + montage ffmpeg calé sur les temps forts.
Usage : reel_mfg_v3.py <dossier_travail> <musique> <debut_musique_s> <bpm> <sortie.mp4> [gain_db]
Les clips doivent être dans <dossier_travail>/clips/<id>.mp4, les polices dans <dossier_travail>/fonts/."""
import sys, os, subprocess, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
TERRA, GREEN, CREAM, GOLD = (168, 67, 42), (31, 61, 54), (246, 242, 236), (224, 178, 92)
work, music, mstart, bpm, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
gain = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
FD = os.path.join(work, 'fonts'); LD = os.path.join(work, 'layers'); os.makedirs(LD, exist_ok=True)
B = 60.0 / bpm

def pf(size, w=700, italic=False):
    f = ImageFont.truetype(os.path.join(FD, 'PlayfairDisplay-Italic%5Bwght%5D.ttf' if italic else 'PlayfairDisplay%5Bwght%5D.ttf'), size)
    f.set_variation_by_axes([w]); return f
def amiri(size, bold=True):
    return ImageFont.truetype(os.path.join(FD, 'Amiri-Bold.ttf' if bold else 'Amiri-Regular.ttf'), size)

def shadowed(draw_fn, size, shadow=0.6, blur=9, dy=6):
    """draw_fn(draw, ox, oy) dessine l'élément sur un calque RGBA ; renvoie le calque avec ombre portée."""
    pad = 40
    lay = Image.new('RGBA', (size[0] + 2 * pad, size[1] + 2 * pad), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(lay), pad, pad)
    a = lay.split()[3].filter(ImageFilter.GaussianBlur(blur))
    sh = Image.new('RGBA', lay.size, (0, 0, 0, 0)); sh.putalpha(a.point(lambda v: int(v * shadow)))
    sh2 = Image.new('RGBA', lay.size, (0, 0, 0, 0)); sh2.paste(sh, (0, dy))
    sh2.alpha_composite(lay); return sh2

def text_layer(txt, font, fill, rtl=False, shadow=0.6):
    tmp = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
    kw = dict(direction='rtl', language='ar') if rtl else {}
    bb = tmp.textbbox((0, 0), txt, font=font, **kw)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    def d(dr, ox, oy): dr.text((ox - bb[0], oy - bb[1]), txt, font=font, fill=fill, **kw)
    return shadowed(d, (w, h), shadow)

def save(name, im): p = os.path.join(LD, name + '.png'); im.save(p); return p, im.size

def gradient_full(top, y0, y1, color, amax, base=0):
    im = Image.new('RGBA', (W, H), color + (0,)); d = ImageDraw.Draw(im)
    for y in range(H):
        if y < y0: a = base
        elif y > y1: a = amax
        else:
            k = (y - y0) / (y1 - y0); a = base + (amax - base) * (k * k * (3 - 2 * k))
        d.line([(0, y), (W, y)], fill=color + (int(a),))
    return im

# --- logo M (tracé du SVG de outils/build.py : viewBox 256, evenodd) ---
def logo(width, color):
    S = 4; vw = 208; vh = 131; sc = width * S / vw
    m = Image.new('L', (int(vw * sc), int(vh * sc)), 0); d = ImageDraw.Draw(m)
    def P(x, y): return ((x - 24) * sc, (y - 72) * sc)
    def disc(cx, cy, r, v):
        a = P(cx - r, cy - r); b = P(cx + r, cy + r); d.ellipse([a, b], fill=v)
    def rect(x0, y0, x1, y1, v): d.rectangle([P(x0, y0), P(x1, y1)], fill=v)
    disc(84, 113, 60, 255); disc(172, 113, 60, 255); rect(24, 113, 232, 203, 255)
    rect(24, 72, 232, 113, 0)  # on retaille le haut avec les deux arcs seulement
    disc(84, 113, 60, 255); disc(172, 113, 60, 255); rect(24, 113, 232, 203, 255)
    rect(24, 203.01, 232, 210, 0)
    # trous
    for cx in (84, 172):
        disc(cx, 113, 28, 0); rect(cx - 28, 113, cx + 28, 203.5, 0)
    # coupe tout ce qui dépasse sous y=203
    m = m.resize((int(vw * sc / S), int(vh * sc / S)), Image.LANCZOS)
    im = Image.new('RGBA', m.size, color + (0,)); im.putalpha(m); return im

L = []  # (fichier, x, y, t_debut, t_fin, duree_anim)
def put(name, im, x, y, t0, t1, anim=0.4):
    if x is None: x = (W - im.size[0]) // 2
    p, s = save(name, im); L.append((p, x, y, t0, t1, anim))

# ---- structure en temps forts (battements) ----
cuts_b = [0, 4, 10, 16, 22, 26]          # débuts de scène en battements
T = [c * B for c in cuts_b]; END = T[-1]

# ---- accroche (scène 0) ----
t0 = T[0]; t1 = T[1]
three = text_layer('3', pf(430, 900), GOLD)
l1 = text_layer('lieux à voir', pf(128, 800), CREAM)
l2 = text_layer('à Marrakech', pf(128, 600, True), CREAM)
rule = Image.new('RGBA', (160, 6), GOLD + (255,))
ar = text_layer('مراكش', amiri(104), GOLD)
y = 520
put('h3', three, None, y, t0 + 0.0, t1); y += three.size[1] - 70
put('h1', l1, None, y, t0 + B, t1); y += l1.size[1] - 40
put('h2', l2, None, y, t0 + 2 * B, t1); y += l2.size[1] - 20
put('hr', shadowed(lambda d, ox, oy: d.rectangle([ox, oy, ox + 160, oy + 6], fill=GOLD), (160, 6)), None, y, t0 + 3 * B - 0.2, t1); y += 40
put('ha', ar, None, y, t0 + 3 * B, t1)

# ---- scènes 1 à 3 ----
places = [
    ('Jemaa el-Fna', 'ساحة جامع الفنا', 'Change de visage du jour au soir'),
    ('Les souks', 'الأسواق', 'Le quartier de l’artisanat'),
    ('La Koutoubia', 'الكتبية', 'Le monument emblème de la ville'),
]
for i, (nm, arab, sub) in enumerate(places, 1):
    a, b = T[i], T[i + 1]
    def ring(d, ox, oy):
        d.ellipse([ox, oy, ox + 150, oy + 150], fill=TERRA + (255,), outline=GOLD + (255,), width=6)
        f = pf(92, 700); bb = d.textbbox((0, 0), str(i), font=f)
        d.text((ox + 75 - (bb[0] + bb[2]) / 2, oy + 75 - (bb[1] + bb[3]) / 2 - 2), str(i), font=f, fill=CREAM)
    put(f'r{i}', shadowed(ring, (150, 150), 0.5), 90 - 40, 980, a, b)
    arl = text_layer(arab, amiri(100), GOLD)
    put(f'a{i}', arl, W - 120 - arl.size[0] + 40, 980 + 75 - arl.size[1] // 2 + 8, a + 0.5 * B, b)
    nl = text_layer(nm, pf(120, 800), CREAM)
    put(f'n{i}', nl, 90 - 40, 1175, a + B, b)
    bar = shadowed(lambda d, ox, oy: d.rectangle([ox, oy, ox + 140, oy + 8], fill=TERRA), (140, 8), 0.4)
    put(f'b{i}', bar, 90 - 40, 1175 + nl.size[1] - 40, a + 1.5 * B, b, 0.3)
    sl = text_layer(sub, pf(52, 500, True), CREAM)
    put(f's{i}', sl, 90 - 40, 1175 + nl.size[1] - 10, a + 2 * B, b)

# ---- calques de fond ----
dark = Image.new('RGBA', (W, H), GREEN + (112,))        # voile pour l'accroche
grad = gradient_full(0, 640, 1400, GREEN, 238, 0)        # bandeau dégradé des scènes
p_dark, _ = save('dark', dark); p_grad, _ = save('grad', grad)

# ---- fin : carte logo ----
endbg = Image.new('RGB', (W, H), GREEN); p_end = os.path.join(LD, 'end.png'); endbg.save(p_end)
lg = logo(420, GOLD)
put('lg', shadowed(lambda d, ox, oy: d.bitmap((ox, oy), lg.split()[3], fill=GOLD + (255,)), lg.size, 0.0), None, 640, T[4] + 0.15, END, 0.5)
t_name = text_layer('Morocco Fan Guide', pf(84, 700), CREAM, shadow=0.0)
put('en', t_name, None, 640 + lg.size[1] + 60, T[4] + B, END)
put('er', shadowed(lambda d, ox, oy: d.rectangle([ox, oy, ox + 120, oy + 6], fill=TERRA), (120, 6), 0.0), None, 640 + lg.size[1] + 60 + t_name.size[1] + 10, T[4] + 1.5 * B, END, 0.3)
t_url = text_layer('moroccofanguide.com', pf(54, 600, True), GOLD, shadow=0.0)
put('eu', t_url, None, 640 + lg.size[1] + 60 + t_name.size[1] + 50, T[4] + 2 * B, END)
t_bio = text_layer('Le guide complet : lien dans la bio', pf(40, 500, False), CREAM, shadow=0.0)
put('eb', t_bio, None, 640 + lg.size[1] + 60 + t_name.size[1] + 50 + t_url.size[1] + 10, T[4] + 2.6 * B, END)

# ---- ffmpeg : un plan à la fois (mémoire limitée), puis concat + audio ----
def run(cmd):
    while True:
        av = int([l for l in open('/proc/meminfo') if l.startswith('MemAvailable')][0].split()[1]) // 1024
        if av > 2000: break
        import time; time.sleep(5)
    subprocess.run(['prlimit', '--as=1600000000', '--'] + cmd, check=True, env=dict(os.environ, MALLOC_ARENA_MAX='1'))

C = lambda n: os.path.join(work, 'clips', n + '.mp4')
fps = 30
segs = [('128301', 1.0, 'wide', 1100, 700), ('137321', 1.0, 'wide', 600, 1000),
        ('137604', 1.5, 'wide', 800, 1100), ('159727', 0.5, 'tower', 0, 0)]
ENV = dict(os.environ, MALLOC_ARENA_MAX='1')
def lim(cmd): return ['prlimit', '--as=1600000000', '--'] + cmd
def memwait():
    while int([l for l in open('/proc/meminfo') if l.startswith('MemAvailable')][0].split()[1]) // 1024 <= 2000:
        import time; time.sleep(5)
parts = []
cache = {}
def layer_img(p):
    if p not in cache: cache[p] = Image.open(p).convert('RGBA')
    return cache[p]
for k in range(5):
    ta, tb = T[k], T[k + 1]; d = tb - ta; nfr = round(d * fps)
    part = os.path.join(work, f'part{k}.mp4'); parts.append(part)
    memwait()
    dec = None
    if k < 4:
        cid, ss, mode, x0, x1 = segs[k]
        if mode == 'wide':
            vf = f"crop=810:1440:x='{x0*0.75:.0f}+({x1*0.75:.0f}-{x0*0.75:.0f})*t/{d:.3f}':y=0,scale=1080:1920:flags=lanczos,fps={fps}"
        else:
            vf = f"crop=608:1080:941:0,scale=1080:1920:flags=lanczos,fps={fps}"
        dec = subprocess.Popen(lim(['ffmpeg', '-v', 'error', '-threads', '2', '-ss', str(ss), '-t', f'{d + 0.2:.3f}', '-i', C(cid), '-an',
                                    '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']), stdout=subprocess.PIPE, env=ENV)
    enc = subprocess.Popen(lim(['ffmpeg', '-y', '-v', 'error', '-threads', '2', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(fps), '-i', '-',
                                '-vf', 'scale=out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', str(fps), part]),
                           stdin=subprocess.PIPE, env=ENV)
    full = {0: p_dark, 1: p_grad, 2: p_grad, 3: p_grad}.get(k)
    ovl = layer_img(full) if full else None
    mine = [(p, x, y, t0 - ta, an) for (p, x, y, t0, t1, an) in L if ta - 1e-6 <= t0 < tb - 1e-6]
    fsz = W * H * 3
    for i in range(nfr):
        t = i / fps
        if dec:
            buf = dec.stdout.read(fsz)
            while len(buf) < fsz:
                more = dec.stdout.read(fsz - len(buf))
                if not more: break
                buf += more
            if len(buf) < fsz: buf = last
            last = buf
            im = Image.frombytes('RGB', (W, H), buf).convert('RGBA')
        else:
            im = Image.new('RGBA', (W, H), GREEN + (255,))
        if ovl is not None: im.alpha_composite(ovl)
        for (p, x, y, r0, an) in mine:
            if t < r0: continue
            lay = layer_img(p); u = min(1.0, (t - r0) / an)
            if u < 1.0:
                lay = lay.copy(); lay.putalpha(lay.split()[3].point(lambda v, u=u: int(v * u)))
            yy = int(round(y + 44 * max(0.0, 1 - (t - r0) / (an + 0.15)) ** 2))
            # découpe pour rester dans le cadre
            im.alpha_composite(lay, (max(0, x), max(0, yy)), (max(0, -x), max(0, -yy)))
        enc.stdin.write(im.convert('RGB').tobytes())
    enc.stdin.close(); enc.wait()
    if dec: dec.stdout.close(); dec.terminate(); dec.wait()
    if enc.returncode: raise SystemExit('encodeur en erreur plan %d' % k)
lst = os.path.join(work, 'list.txt')
open(lst, 'w').write(''.join(f"file '{p}'\n" for p in parts))
vid = os.path.join(work, 'video_noaudio.mp4')
run(['ffmpeg', '-y', '-v', 'error', '-threads', '2', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', vid])
aud = os.path.join(work, 'audio.m4a')
run(['ffmpeg', '-y', '-v', 'error', '-threads', '2', '-ss', f'{mstart:.3f}', '-t', f'{END:.3f}', '-i', music, '-vn', '-af',
     f'volume={gain}dB,alimiter=limit=0.89,afade=t=in:st=0:d=0.7,afade=t=out:st={END-1.8:.3f}:d=1.8',
     '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-ac', '2', aud])
run(['ffmpeg', '-y', '-v', 'error', '-threads', '2', '-i', vid, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
print('ok', END, [round(t, 2) for t in T])
