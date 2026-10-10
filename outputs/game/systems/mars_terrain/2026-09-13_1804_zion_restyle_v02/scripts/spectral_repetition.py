#!/usr/bin/env python3
"""2-D repetition analysis of 1 km height maps (export_heightmaps.gd).

Why 2-D: v01's dunes drift in phase along a line, so a 1-D autocorrelation over 4 km averaged them away
(probe r1: 0.12), yet the eye sees rows of parallel ridges. In 2-D the rows show up as power concentrated
at one direction and one wavelength.

For each map: remove a plane, Hann window, FFT; within the 30-400 m wavelength band report
 - concentration: share of band power in the strongest 1% of frequency bins (random ≈ low, ridge rows ≈ high)
 - anisotropy: strongest 10° direction sector / mean sector (1 = no preferred direction)
 - dominant wavelength and direction.
Also writes a hillshade + spectrum sheet for the explainer page.
Usage: python3 spectral_repetition.py <batch dir> <tag>
"""
from pathlib import Path
import json, sys
import numpy as np
from PIL import Image, ImageDraw


def hillshade(h, step, az=315.0, alt=35.0):
    gy, gx = np.gradient(h, step)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    a, e = np.radians(az), np.radians(alt)
    s = np.sin(e) * np.cos(slope) + np.cos(e) * np.sin(slope) * np.cos(a - aspect)
    return np.clip(s, 0, 1)


def highpass(h, step, sigma_m=60.0):
    # r1 removed only a plane: the 300-400 m hills then owned the band and hid the dunes (old dune site scored lowest).
    n = h.shape[0]
    f = np.fft.fftfreq(n, d=step)
    FX, FZ = np.meshgrid(f, f)
    g = np.exp(-2.0 * (np.pi * sigma_m) ** 2 * (FX ** 2 + FZ ** 2))
    d = h - h.mean()
    return d - np.real(np.fft.ifft2(np.fft.fft2(d) * g))


def analyse(h, step):
    n = h.shape[0]
    r = highpass(h, step)
    win = np.outer(np.hanning(n), np.hanning(n))
    P = np.abs(np.fft.fftshift(np.fft.fft2(r * win))) ** 2
    f = np.fft.fftshift(np.fft.fftfreq(n, d=step))
    FX, FZ = np.meshgrid(f, f)
    K = np.hypot(FX, FZ)
    band = (K >= 1 / 200.0) & (K <= 1 / 30.0)
    # Half plane only (the spectrum of a real map is symmetric).
    half = band & ((FZ > 0) | ((FZ == 0) & (FX > 0)))
    p = P[half]
    total = p.sum()
    top = np.sort(p)[::-1]
    k1 = max(1, int(len(top) * 0.01))
    concentration = float(top[:k1].sum() / total)
    ang = (np.degrees(np.arctan2(FZ[half], FX[half])) % 180.0)
    sectors = np.bincount((ang // 10).astype(int), weights=p, minlength=18)[:18]
    anisotropy = float(sectors.max() / sectors.mean())
    i = np.argmax(p)
    # Second peak of the 2-D autocorrelation (window-corrected): rows of equally spaced ridges correlate
    # strongly with themselves one spacing away; random relief does not. r2's ring peak only measured the
    # high-pass slope, so this is the headline repetition number.
    F = np.fft.fft2(r * win, s=(2 * n, 2 * n))
    ac = np.fft.fftshift(np.real(np.fft.ifft2(np.abs(F) ** 2)))
    W = np.fft.fft2(win, s=(2 * n, 2 * n))
    aw = np.fft.fftshift(np.real(np.fft.ifft2(np.abs(W) ** 2)))
    ok = aw > aw.max() * 0.25
    acn = np.where(ok, ac / np.where(ok, aw, 1.0), 0.0)
    acn /= acn[n, n]
    yy, xx = np.mgrid[0:2 * n, 0:2 * n]
    rr = np.hypot(xx - n, yy - n) * step
    r0 = 40.0
    for a in np.arange(0.0, 300.0, 2 * step):
        ring = acn[(rr >= a) & (rr < a + 2 * step) & ok]
        if ring.size and ring.mean() <= 0.0:
            r0 = max(a, 2 * step)
            break
    m = (rr > r0) & (rr < 300.0) & ok
    k2 = np.argmax(np.where(m, acn, -np.inf))
    second = float(acn.ravel()[k2])
    # Ring peak: a dominant spacing shows as one hot radius in the radially averaged spectrum.
    kb = np.linspace(1 / 200.0, 1 / 30.0, 25)
    idx = np.digitize(K[half], kb)
    radial = np.array([p[idx == b].mean() if (idx == b).any() else 0.0 for b in range(1, len(kb))])
    ring_peak = float(radial.max() / np.median(radial[radial > 0]))
    return {'autocorr_second_peak': round(second, 3), 'autocorr_second_peak_at_m': round(float(rr.ravel()[k2]), 1), 'central_lobe_m': round(float(r0), 1),
            'concentration_top1pct': round(concentration, 4), 'anisotropy': round(anisotropy, 3), 'ring_peak': round(ring_peak, 2),
            'ring_peak_wavelength_m': round(float(1 / (0.5 * (kb[radial.argmax()] + kb[radial.argmax() + 1]))), 1),
            'dominant_wavelength_m': round(float(1 / K[half][i]), 1), 'dominant_direction_deg': round(float(ang[i]), 1),
            'rms_m': round(float(r.std()), 2)}, P, band


def main():
    batch = Path(sys.argv[1]).resolve()
    tag = sys.argv[2]
    hdir = batch / 'data/heightmaps'
    meta = json.loads((hdir / f'heightmaps_{tag}.json').read_text())
    names = [k for k in meta if k != 'tag']
    out = {'tag': tag, 'band_m': [30, 400], 'maps': {}}
    tiles = []
    for name in names:
        m = meta[name]
        n = m['n']
        h = np.fromfile(hdir / f'{name}.f32', dtype='<f4').reshape(n, n).astype(np.float64)
        res, P, band = analyse(h, m['step'])
        res['origin'] = [m['x0'], m['z0']]
        out['maps'][name] = res
        hs = (hillshade(h, m['step']) * 255).astype(np.uint8)
        spec = np.log10(P + 1e-9)
        spec = np.where(band, spec, np.nan)
        lo, hi = np.nanpercentile(spec, 5), np.nanpercentile(spec, 99.9)
        spec = np.nan_to_num((spec - lo) / (hi - lo), nan=0.0).clip(0, 1)
        c = spec.shape[0] // 2
        crop = spec[c - 40:c + 40, c - 40:c + 40]
        tiles.append((name, res, Image.fromarray(hs).resize((360, 360)), Image.fromarray((crop * 255).astype(np.uint8)).resize((160, 160), Image.NEAREST)))
    sheet = Image.new('RGB', (40 + 380 * len(tiles), 620), (245, 242, 238))
    d = ImageDraw.Draw(sheet)
    for k, (name, res, hs, sp) in enumerate(tiles):
        x = 20 + 380 * k
        d.text((x, 8), name, fill=(20, 20, 20))
        sheet.paste(hs.convert('RGB'), (x, 28))
        sheet.paste(sp.convert('RGB'), (x, 400))
        d.text((x + 170, 380), f"repeat {res['autocorr_second_peak']:.2f} @ {res['autocorr_second_peak_at_m']:.0f} m", fill=(150, 30, 20))
        d.text((x + 170, 400), f"concentration {res['concentration_top1pct']:.3f}", fill=(20, 20, 20))
        d.text((x + 170, 420), f"anisotropy {res['anisotropy']:.2f}", fill=(20, 20, 20))
        d.text((x + 170, 440), f"peak {res['dominant_wavelength_m']:.0f} m @ {res['dominant_direction_deg']:.0f} deg", fill=(20, 20, 20))
        d.text((x + 170, 460), f"rms {res['rms_m']:.1f} m", fill=(20, 20, 20))
        d.text((x + 170, 480), f"ring peak {res['ring_peak']:.1f} @ {res['ring_peak_wavelength_m']:.0f} m", fill=(20, 20, 20))
    sheet.save(batch / f'renders/comparison/heightmap_repetition_{tag}.png')
    (batch / f'data/spectral_repetition_{tag}.json').write_text(json.dumps(out, indent=2))
    print(json.dumps(out['maps'], indent=1))


if __name__ == '__main__':
    main()
