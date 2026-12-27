"""One sheet for one critic round. sheet.py OUT.jpg FILM.mp4 [--n 64] [--from S] [--to S]  |  sheet.py OUT.jpg PICTURE PICTURE ..."""
import argparse, math, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FILMS = {'.mp4', '.mov', '.webm', '.mkv'}
W = 2560


def run(*cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf8', errors='replace')
    if r.returncode:
        sys.exit(f'REFUSED: {cmd[0]} failed: {r.stderr[-400:]}')
    return r


def sheet(cells, out, cols):
    w = (W - 4 * (cols - 1)) // cols
    h = max(round(im.height * w / im.width) for im, _ in cells)
    page = Image.new('RGB', (W, math.ceil(len(cells) / cols) * (h + 24)), 'black')
    pen, font = ImageDraw.Draw(page), ImageFont.load_default(18)
    for i, (im, name) in enumerate(cells):
        x, y = i % cols * (w + 4), i // cols * (h + 24)
        pen.text((x + 4, y + 1), name, 'white', font)
        page.paste(im.convert('RGB').resize((w, round(im.height * w / im.width))), (x, y + 22))
    page.save(out, quality=88)
    print(f'{out}: {len(cells)} pictures, {page.width}x{page.height}')


def numbers(film):
    r = run('ffmpeg', '-hide_banner', '-nostats', '-i', film, '-vf', 'scale=480:-2,freezedetect=n=0.0008:d=0.6,blackdetect=d=0.05',
            '-af', 'ebur128=peak=true', '-f', 'null', '-') if has_sound(film) else \
        run('ffmpeg', '-hide_banner', '-nostats', '-i', film, '-vf', 'scale=480:-2,freezedetect=n=0.0008:d=0.6,blackdetect=d=0.05', '-an', '-f', 'null', '-')
    t = r.stderr
    starts, lengths = re.findall(r'freeze_start: ([\d.]+)', t), re.findall(r'freeze_duration: ([\d.]+)', t)
    print('still stretches over 0.6 s:', [f'{float(s):.1f} s for {float(d):.1f}' for s, d in zip(starts, lengths)] or 'none',
          '(one runs to the end)' if len(starts) > len(lengths) else '', f'total {sum(map(float, lengths)):.1f} s')
    print('black:', re.findall(r'black_start:([\d.]+)', t) or 'none')
    end = t[t.rfind('Summary:'):] if 'Summary:' in t else ''
    print('sound:', re.sub(r'\s+', ' ', ' '.join(re.findall(r'(?:I|LRA|Peak):\s+\S+ \S+', end))) or 'NONE')


def has_sound(film):
    return bool(run('ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', film).stdout.strip())


def main():
    p = argparse.ArgumentParser()
    p.add_argument('out'); p.add_argument('files', nargs='+')
    p.add_argument('--n', type=int, default=64); p.add_argument('--from', dest='a', type=float, default=0); p.add_argument('--to', dest='b', type=float)
    o = p.parse_args()
    for f in o.files:
        if not Path(f).is_file():
            sys.exit(f'REFUSED: no such file: {f}')
    if Path(o.files[0]).suffix.lower() not in FILMS:
        cells = [(Image.open(f), Path(f).stem) for f in o.files]
        return sheet(cells, o.out, min(len(cells), max(2, math.ceil(math.sqrt(len(cells))))))
    film = o.files[0]
    length = float(run('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', film).stdout)
    b = min(o.b or length, length)
    if not 0 <= o.a < b or o.n < 1:
        sys.exit(f'REFUSED: --from {o.a} --to {b} does not fit a film of {length:.1f} s')
    print(f'{film}: {length:.2f} s, shown {o.a:.1f} to {b:.1f}')
    step = (b - o.a) / o.n
    with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(1) as side:
        measured = side.submit(numbers, film)
        run('ffmpeg', '-v', 'error', '-ss', str(o.a), '-t', str(b - o.a), '-i', film, '-vf', f'fps={1 / step}:round=up:start_time=0,scale=640:-2', f'{d}/%04d.png')
        cells = [(Image.open(f).copy(), f'{min(b, o.a + i * step):.1f} s') for i, f in enumerate(sorted(Path(d).glob('*.png'))[:o.n])]
        measured.result()
    if len(cells) < o.n:
        print(f'only {len(cells)} of {o.n} pictures came out')
    sheet(cells, o.out, 8 if o.n > 36 else 6 if o.n > 12 else 4)


main()
