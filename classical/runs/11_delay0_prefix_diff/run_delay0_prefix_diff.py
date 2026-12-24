"""Phase B track 2: delay=0 + pre-fix core diff rerun.

Reruns, with current core, every archived episode cell in runs/01..08
affected by (i) delay=0 delivery fix (pre-fix: t+0 arrivals never
delivered in-loop, strikes resolved only in horizon drain, peace
impossible; post-fix: delivered at start of next round, 1-round
reactive lag) or (ii) sorted(inbox) tie-crash exclusions/retries.
Each cell at boom_anticipation alpha=0 (pre-revision EU; isolates
core-fix effect) AND alpha=1 (revised book preset), paired seeds,
n=500/cell/alpha. Plus delay sweep p*, delay-0 mechanism traces +
counterfactuals, and full 37-cell edge catalogue rerun.

Seeds: cell i seed0 = 720000 + 600*i, n=500, same seeds both alphas
(paired). Core/FINDINGS/MODEL untouched. Nothing to GitHub.
"""
from __future__ import annotations
import csv, hashlib, json, math, os, statistics, sys, time
from dataclasses import asdict, replace
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from book_dark_forest import book_preset, shipped_like_preset, run_episode

N = 500
SEED_BASE, SEED_STRIDE = 720000, 600
_cell_idx = [0]

def next_seed():
    s = SEED_BASE + SEED_STRIDE * _cell_idx[0]
    _cell_idx[0] += 1
    return s

def wilson(k, n, z=1.959964):
    if n == 0: return (float('nan'),) * 2
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)

def agg(rows):
    n = len(rows)
    out = {'n': n, 'crashes': 0}
    for key in ('any_strike', 'mutual_survival', 'eliminated_any'):
        k = sum(int(r[key]) for r in rows)
        lo, hi = wilson(k, n)
        out[key] = k / n; out[key + '_lo'] = lo; out[key + '_hi'] = hi
        out[key + '_k'] = k
    k = sum(1 for r in rows if r['peace_frac'] > 0)
    lo, hi = wilson(k, n)
    out['peace_any'] = k / n; out['peace_any_lo'] = lo; out['peace_any_hi'] = hi
    for key in ('peace_frac', 'hide_frac', 'signal_frac', 'rounds_played',
                'payoff_a', 'payoff_b'):
        out['mean_' + key] = sum(float(r[key]) for r in rows) / n
    out['mean_max_q'] = sum((r['max_q_a'] + r['max_q_b']) / 2 for r in rows) / n
    out['mean_final_b'] = sum((r['final_b_a'] + r['final_b_b']) / 2 for r in rows) / n
    fsr = [r['first_strike_round'] for r in rows if r['first_strike_round'] >= 0]
    out['median_first_strike_cond'] = statistics.median(fsr) if fsr else ''
    out['mean_first_strike_cond'] = sum(fsr) / len(fsr) if fsr else ''
    out['frac_strike_le2'] = sum(1 for r in rows if 0 <= r['first_strike_round'] <= 2) / n
    out['frac_strike_le5'] = sum(1 for r in rows if 0 <= r['first_strike_round'] <= 5) / n
    return out

def run_job(job):
    """job: dict with preset, overrides, seed0, trace flag. Runs alpha 0+1 paired."""
    out = []
    for alpha in (0.0, 1.0):
        kw = dict(job['overrides']); kw['boom_anticipation'] = alpha
        if job.get('trace'): kw['trace'] = True
        cfg = (book_preset if job['preset'] == 'book' else shipped_like_preset)(**kw)
        rows, crashes = [], 0
        for i in range(N):
            try:
                rows.append(run_episode(replace(cfg, seed=job['seed0'] + i)))
            except Exception:
                crashes += 1
        r = {k: v for k, v in job.items() if k != 'overrides'}
        r['overrides'] = json.dumps(job['overrides'], sort_keys=True)
        r['alpha'] = alpha
        r.update(agg(rows)); r['crashes'] = crashes
        if job.get('trace'):
            r.update(trace_agg(rows, job['overrides'].get('delay', 8)))
        out.append(r)
    return out

def trace_agg(rows, delay):
    n = len(rows)
    fsig, fmut, gaps, sig_before, mut_before, peace_proxy = [], [], [], 0, 0, []
    for r in rows:
        tr = r.get('trace') or []
        sig = {'a': None, 'b': None}
        for row in tr:
            for side in ('a', 'b'):
                if sig[side] is None and row['act_' + side] == 'S':
                    sig[side] = row['round']
        first_sig = min([v for v in sig.values() if v is not None], default=None)
        mut_sig = max(sig.values()) if all(v is not None for v in sig.values()) else None
        fsr = r['first_strike_round'] if r['first_strike_round'] >= 0 else None
        if first_sig is not None: fsig.append(first_sig)
        if mut_sig is not None:
            fmut.append(mut_sig)
            # proxy earliest verified-peace round: mutual signals received
            # (arrival = send+delay, processed next round start if delay=0)
            arr = mut_sig + max(delay, 1)
            peace_proxy.append(max(arr, 3))
        if fsr is not None:
            if first_sig is not None and first_sig < fsr: sig_before += 1
            if mut_sig is not None and mut_sig < fsr: mut_before += 1
            if first_sig is not None: gaps.append(fsr - first_sig)
    med = lambda v: statistics.median(v) if v else ''
    return {
        'frac_any_signal': len(fsig) / n,
        'median_first_signal_cond': med(fsig),
        'frac_mutual_signal_sent': len(fmut) / n,
        'median_mutual_signal_cond': med(fmut),
        'median_peace_proxy_cond': med(peace_proxy),
        'frac_signal_before_strike_of_strikes': sig_before / max(1, sum(r['any_strike'] for r in rows)),
        'frac_mutual_signal_before_strike_of_strikes': mut_before / max(1, sum(r['any_strike'] for r in rows)),
        'median_strike_minus_first_signal_cond': med(gaps),
    }

def read_csv(p):
    with open(ROOT / p) as f: return list(csv.DictReader(f))

def diff_fields(arch_rate, arch_n, new_rate, new_n):
    if arch_rate is None or arch_rate == '': return {'arch_rate': '', 'diff_vs_arch': '', 'z_vs_arch': '', 'changed_vs_arch': ''}
    a, nn = float(arch_rate), int(float(arch_n))
    se = math.sqrt(a * (1 - a) / nn + new_rate * (1 - new_rate) / new_n)
    z = (new_rate - a) / se if se > 0 else (0.0 if new_rate == a else math.inf)
    return {'arch_rate': a, 'arch_n': nn, 'diff_vs_arch': new_rate - a,
            'z_vs_arch': z, 'changed_vs_arch': int(abs(z) > 1.96)}

# ------------------------------------------------------------------ jobs
def build_jobs():
    jobs = []
    def add(section, cell, preset, overrides, arch_rate=None, arch_n=None,
            arch_peace=None, arch_median_fsr=None, note='', trace=False):
        jobs.append(dict(section=section, cell=cell, preset=preset,
                         overrides=overrides, seed0=next_seed(),
                         arch_rate=arch_rate, arch_n=arch_n,
                         arch_peace=arch_peace, arch_median_fsr=arch_median_fsr,
                         note=note, trace=trace))

    FB = dict(force_both_benevolent=True)
    # --- A1: track01 benevolent delay0, 5 k-combos x 10 priors
    for r in read_csv('runs/01_chain_dynamics/b_phase_benevolent.csv'):
        if r['delay'] == '0':
            add('A1_01_benevolent_delay0',
                f"k{r['k_a']}{r['k_b']}_p{r['p_hostile']}_d0", 'book',
                dict(FB, p_hostile=float(r['p_hostile']), k_a=int(r['k_a']),
                     k_b=int(r['k_b']), delay=0),
                r['strike_rate'], r['n'], r['peace_frac'], r['tts_median'])
    # --- A2: track01 type-draw delay0, 2 k x 10 priors
    for r in read_csv('runs/01_chain_dynamics/b_phase_typedraw_subset.csv'):
        if r['delay'] == '0':
            add('A2_01_typedraw_delay0',
                f"k{r['k_a']}{r['k_b']}_p{r['p_hostile']}_d0", 'book',
                dict(p_hostile=float(r['p_hostile']), k_a=int(r['k_a']),
                     k_b=int(r['k_b']), delay=0),
                r['strike_rate'], r['n'], r.get('peace_frac'), r.get('tts_median'))
    # --- A3: track04 section a delay0, 3 priors x 6 p_boom
    for r in read_csv('runs/04_tech_resources/section_a.csv'):
        if r['delay'] == '0':
            add('A3_04_boom_delay0',
                f"p{r['p_hostile']}_pboom{r['p_boom']}_d0", 'book',
                dict(FB, p_hostile=float(r['p_hostile']), delay=0,
                     p_boom=float(r['p_boom'])),
                r['any_strike'], r['n'], r['peace_frac'], r['fsr_median_cond'])
    # --- A4/A5: track07 delay_0 handled in edge section; track08 tornado delay0
    # tornado overrides: all PARAMS at centre, delay=0 (see run_sensitivity.py)
    centre = dict(p_hostile=0.25, silence_lr=1.05, elim_loss=200.0, tau=0.1,
                  detection_hazard=0.06, retaliation_certainty=0.1,
                  leth_equal=0.95, strike_cost=2.0, signal_lik_h=0.85,
                  signal_lik_b=0.85, peace_payoff=2.5, resource_gain=0.1,
                  p_boom=0.02, k_a=2, k_b=2)
    torn = { (r['param'], r['level']): r for r in read_csv('runs/08_sensitivity/tornado.csv') }
    add('A5_08_tornado_delay0', 'tornado_delay_low0', 'book',
        dict(FB, delay=0, **centre),
        torn[('delay','low')]['strike_rate'], torn[('delay','low')]['n'])
    # --- A6: track08 null comparison delay0, book + shipped_like, 5 priors
    for r in read_csv('runs/08_sensitivity/null_comparison.csv'):
        if r['delay'] == '0':
            add('A6_08_null_delay0', f"book_p{r['p_hostile']}_d0", 'book',
                dict(FB, p_hostile=float(r['p_hostile']), delay=0, k_a=2, k_b=2),
                r['book_rate'], r['book_n'])
            add('A6_08_null_delay0', f"shipped_like_p{r['p_hostile']}_d0",
                'shipped_like',
                dict(FB, p_hostile=float(r['p_hostile']), delay=0, k_a=2, k_b=2),
                r['shipped_like_rate'], r['shipped_like_n'],
                note='shipped_like preset (alpha toggled on it); deprecated proxy')
    # --- A7: track08 LHS delay0 sets (12) + B3 LHS crash sets (5)
    lhs = read_csv('runs/08_sensitivity/lhs_sets.csv')
    def lhs_ov(r):
        ov = {k: float(r[k]) for k in ('p_hostile','silence_lr','elim_loss','tau',
              'detection_hazard','retaliation_certainty','leth_equal',
              'strike_cost','signal_lik_h','peace_payoff','resource_gain','p_boom')}
        ov.update(delay=int(float(r['delay'])), k_a=int(float(r['k'])),
                  k_b=int(float(r['k'])), signal_lik_b=0.85, **FB)
        return ov
    for r in lhs:
        if r['delay'] == '0':
            add('A7_08_lhs_delay0', f"lhs_set{r['set']}_d0", 'book', lhs_ov(r),
                r['strike_rate'], r['n'], r['peace_frac'])
    for r in lhs:
        if int(float(r['crashes'])) > 0:
            add('B3_08_lhs_inboxtie', f"lhs_set{r['set']}_d{r['delay']}_crash{r['crashes']}",
                'book', lhs_ov(r), r['strike_rate'], r['n'], r['peace_frac'],
                note='1/100 ep excluded pre-fix')
    # --- B1: track02 cell389 retried whole-cell (detection_hazard_0, p=0.2)
    r389 = [r for r in read_csv('runs/02_communication/results_all.csv')
            if r['cell_idx'] == '389'][0]
    add('B1_02_inboxtie_retry', 'detection_hazard_0_p0.2', 'book',
        dict(FB, p_hostile=0.2, detection_hazard=0.0),
        r389['any_strike'], r389['n'], r389['peace_frac'],
        note='archived cell retried at seed0+500 after tie crash')
    # --- B4: track08 tornado delay30 (1/300 excluded)
    add('B4_08_tornado_inboxtie', 'tornado_delay_high30', 'book',
        dict(FB, delay=30, **centre),
        torn[('delay','high')]['strike_rate'], torn[('delay','high')]['n'],
        note='1/300 ep excluded pre-fix')
    # (B2 track07 detection_hazard_0 is in edge catalogue below.)

    # --- C: delay sweep p* (k22 benevolent), delays x priors
    priors = [0.001, 0.002, 0.005, 0.01, 0.015, 0.02, 0.03, 0.05, 0.08,
              0.10, 0.12, 0.15, 0.20, 0.25]
    # archived k22 benevolent rates for delay 0/2/8/20 (track01)
    arch01 = {(int(r['delay']), float(r['p_hostile'])): r
              for r in read_csv('runs/01_chain_dynamics/b_phase_benevolent.csv')
              if r['k_a'] == '2' and r['k_b'] == '2'}
    for d in (0, 1, 2, 4, 8, 20, 40, 60, 1000):
        for p in priors:
            a = arch01.get((d, p))
            add('C_delay_sweep', f'd{d}_p{p}', 'book',
                dict(FB, p_hostile=p, delay=d),
                a['strike_rate'] if a else None, a['n'] if a else None,
                a['peace_frac'] if a else None,
                a['tts_median'] if a else None)
    # --- D: mechanism traces delay 0/1/2/8 x p .03/.10/.25
    for d in (0, 1, 2, 8):
        for p in (0.03, 0.10, 0.25):
            add('D_mechanism_trace', f'd{d}_p{p}', 'book',
                dict(FB, p_hostile=p, delay=d, trace=True), trace=True)
    # --- D2: delay0 counterfactuals
    variants = {
        'base': {},
        'silence_lr1': dict(silence_lr=1.0),
        'p_detect_signal0': dict(p_detect_signal=0.0),
        'credible_signals': dict(signal_lik_h=0.15, signal_lik_b=0.85),
        'start_exposed': dict(start_exposed=True),
        'detection_hazard0': dict(detection_hazard=0.0),
        'verify_rounds0': dict(verify_rounds=0),
        'lethality0': dict(leth_equal=0.0, leth_adv=0.0, leth_disadv=0.0),
    }
    for name, ov in variants.items():
        for p in (0.03, 0.10, 0.25):
            add('D2_delay0_counterfactual', f'{name}_p{p}', 'book',
                dict(FB, p_hostile=p, delay=0, trace=True, **ov), trace=True)
    # --- E: edge catalogue 37 cells
    for r in read_csv('runs/07_edge_analytic/edge_catalogue.csv'):
        ov = json.loads(r['overrides'])
        kw = dict(FB); kw.update(ov)
        add('E_edge_catalogue', r['cell'], 'book', kw,
            r['any_strike'], r['n'], r['mean_peace_frac'],
            r['median_first_strike_cond'],
            note=f"archived crashes={r['n_crashed']}/{r['n_attempted']}")
    return jobs

def pstar(pts):
    """pts sorted (p, rate). Linear interp crossing 0.5."""
    if pts[0][1] >= 0.5: return None, f'<= {pts[0][0]} (rate {pts[0][1]:.3f} at grid min)'
    for (p0, y0), (p1, y1) in zip(pts, pts[1:]):
        if y0 < 0.5 <= y1:
            return p0 + (0.5 - y0) * (p1 - p0) / (y1 - y0), 'interpolated'
    return None, f'never (max {pts[-1][1]:.3f} at p={pts[-1][0]})'

def main():
    t0 = time.time()
    jobs = build_jobs()
    print(f'{len(jobs)} cells x2 alpha x n={N} = {len(jobs)*2*N} episodes', flush=True)
    with Pool(4) as pool:
        results = []
        for i, out in enumerate(pool.imap_unordered(run_job, jobs, chunksize=1), 1):
            results.extend(out)
            if i % 50 == 0:
                print(f'  {i}/{len(jobs)} cells ({time.time()-t0:.0f}s)', flush=True)
    for r in results:
        r.update(diff_fields(r.pop('arch_rate'), r.pop('arch_n'),
                             r['any_strike'], r['n']))
    results.sort(key=lambda r: (r['section'], r['cell'], r['alpha']))
    # write per-section CSVs + combined
    sections = sorted({r['section'] for r in results})
    def write(name, rows):
        keys = []
        for r in rows:
            for k in r:
                if k not in keys: keys.append(k)
        with open(HERE / name, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
        print('wrote', name, len(rows))
    write('all_cells.csv', results)
    write('affected_cells_diff.csv',
          [r for r in results if r['section'][0] in 'AB'])
    write('delay_sweep.csv', [r for r in results if r['section'] == 'C_delay_sweep'])
    write('mechanism_trace.csv',
          [r for r in results if r['section'].startswith('D')])
    write('edge_catalogue_rerun.csv',
          [r for r in results if r['section'] == 'E_edge_catalogue'])
    # p* table
    sweep = [r for r in results if r['section'] == 'C_delay_sweep']
    arch_pstar = {}
    for r in read_csv('runs/01_chain_dynamics/b_thresholds_book.csv'):
        if r['k_a'] == '2' and r['k_b'] == '2':
            arch_pstar[int(r['delay'])] = float(r['p_star_50'])
    rows = []
    for d in (0, 1, 2, 4, 8, 20, 40, 60, 1000):
        row = {'delay': d, 'archived_pstar_track01_k22': arch_pstar.get(d, '')}
        for alpha in (0.0, 1.0):
            pts = sorted((json.loads(r['overrides'])['p_hostile'], r['any_strike'])
                         for r in sweep if r['alpha'] == alpha
                         and json.loads(r['overrides'])['delay'] == d)
            v, note = pstar(pts)
            row[f'pstar_alpha{int(alpha)}'] = v if v is not None else ''
            row[f'pstar_alpha{int(alpha)}_note'] = note
            row[f'rate_p025_alpha{int(alpha)}'] = dict(pts)[0.25]
            row[f'rate_p003_alpha{int(alpha)}'] = dict(pts)[0.03]
            row[f'rate_p010_alpha{int(alpha)}'] = dict(pts)[0.10]
        rows.append(row)
    write('delay_pstar.csv', rows)
    core_hash = hashlib.sha256((ROOT / 'book_dark_forest.py').read_bytes()).hexdigest()
    cfg = {
        'task': 'Phase B track 2 delay=0 + pre-fix core diff',
        'date': '2026-12-24', 'n_per_cell_alpha': N,
        'seed_base': SEED_BASE, 'seed_stride': SEED_STRIDE,
        'seed_rule': 'cell seed0=720000+600*cell_index (build order in script); '
                     'same 500 seeds for alpha=0 and alpha=1 (paired); '
                     'per-cell seed0 in CSVs',
        'cells': len(jobs), 'episodes': len(jobs) * 2 * N,
        'core_sha256': core_hash,
        'book_preset_alpha1': asdict(book_preset(force_both_benevolent=True)),
        'book_preset_alpha0_note': 'same with boom_anticipation=0',
        'changed_definition': '|z|>1.96 two-proportion vs archived (unpaired); '
                              'alpha0 diff = core-fix effect, alpha1-arch = '
                              'core-fix + anticipation',
        'wall_s': round(time.time() - t0, 1),
    }
    with open(HERE / 'config.json', 'w') as f: json.dump(cfg, f, indent=1)
    print(json.dumps({k: cfg[k] for k in ('cells','episodes','wall_s')}, indent=1))

if __name__ == '__main__':
    main()
