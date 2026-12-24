/* Fast C port of population_tau.py episode logic (same design/formulas,
 * own RNG stream; validated statistically against the Python harness and
 * Track-5 summary, and q/gain grid vs the Python replica via --grid).
 * CLI: N mode spacing mal prior alpha tau_q tau_choice n_ep seed0
 * mode: 0=broadcast 1=pairwise.  CSV episode rows to stdout. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>

#define MAXN 50
#define T 60
#define LETH 0.95

static uint64_t rng_state;
static uint64_t splitmix64(void) {
    uint64_t z = (rng_state += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static double exp_clamped(double x) { return x < -50.0 ? 0.0 : exp(x); }
static double urand(void) { /* [0,1) */
    return (splitmix64() >> 11) * (1.0 / 9007199254740992.0);
}

/* constants (mirror _Consts / book_preset) */
static double A_, L_, premium_coef, c0_, c1_, c2_, retal_die, safe_;
static double delta_c0, delta_c1;
static const double DISCOUNT = 0.98, ELIM_LOSS = 200.0, SILENCE_LR = 1.05;
static const double OBS_LR = 3.0, RESOURCE_GAIN = 0.1, P_BOOM = 0.02;

static void init_consts(void) {
    A_ = (1.0 - pow(DISCOUNT, T)) / (1.0 - DISCOUNT);
    L_ = A_ + ELIM_LOSS;
    double alpha_r = 1.0 - 0.1 * LETH;
    double beta = 0.1 * LETH * ELIM_LOSS;
    safe_ = A_ + RESOURCE_GAIN * A_;
    double K = LETH * safe_ + (1.0 - LETH) * (-beta);
    double d = (1.0 - LETH) * alpha_r;
    double s0 = -2.0 + K + d * A_;            /* strike_cost=2 */
    double s1 = -(K + d * A_) - d * L_ - ELIM_LOSS;
    double s2 = d * L_;
    c0_ = (s0 - A_) / A_;
    c1_ = (s1 + L_) / A_;
    c2_ = s2 / A_;
    premium_coef = 0.8 * (2.5 - 1.0) * A_;    /* verify_prob*(peace-hide)*A */
    retal_die = 0.1 * LETH;
    delta_c0 = safe_ - (1.0 - retal_die) * A_ + retal_die * ELIM_LOSS;
    delta_c1 = (1.0 - retal_die) * L_;
}

static double gain_fn(double p_die, double delta) {
    return c0_ + p_die * (c1_ + c2_ * p_die)
         + (delta / A_) * ((1.0 - p_die) * (1.0 - LETH) * (1.0 - retal_die) - 1.0);
}

/* boom terms for a delay H (float ok for aggregate) */
static void boom_terms(double H, double alpha, double *leth_eff, double *delta_coef) {
    double pb = 1.0 - pow(1.0 - P_BOOM, H);
    *leth_eff = LETH + alpha * pb * (0.99 - LETH);
    double e_mine = (1-pb)*(1-pb)*LETH + pb*(1-pb)*0.99
                  + (1-pb)*pb*0.5 + pb*pb*LETH;
    *delta_coef = alpha * pow(DISCOUNT, H) * (e_mine - LETH);
}

typedef struct { int kind, s, r; } Event; /* 0 signal 1 strike 2 observe */
#define MAXEV 20000
static Event events[T + 400][MAXEV];
static int nevents[T + 400];

int main(int argc, char **argv) {
    init_consts();
    if (argc > 1 && strcmp(argv[1], "--grid") == 0) {
        /* print q,gain for grid: alpha tau delay b m p_exp */
        double alpha = atof(argv[2]), tau = atof(argv[3]);
        int delays[] = {1, 4, 12, 40};
        double bs[] = {0.0, 0.05, 0.1, 0.25, 0.6, 0.999};
        double ms[] = {0.0, 0.1, 0.25, 0.6};
        double pes[] = {0.0, 0.3, 0.8, 1.0};
        for (int di = 0; di < 4; di++) for (int bi = 0; bi < 6; bi++)
        for (int mi = 0; mi < 4; mi++) for (int pi = 0; pi < 4; pi++) {
            int delay = delays[di]; double b = bs[bi], m = ms[mi], pe = pes[pi];
            double leth_eff, delta_coef;
            boom_terms(delay, alpha, &leth_eff, &delta_coef);
            double disc_prem = premium_coef * pow(DISCOUNT, delay);
            double p_o = pe * m * leth_eff;
            double delta_o = delta_coef * m * (delta_c0 + delta_c1 * p_o);
            double eu_h = A_ - p_o * L_ + delta_o;
            double eu_s = A_ + disc_prem - m * (leth_eff * L_ + disc_prem) + delta_o;
            double eu_x = eu_h + A_ * gain_fn(p_o, delta_o);
            double p_strike;
            if (tau <= 1e-9) p_strike = (eu_x > eu_h && eu_x > eu_s) ? 1.0 : 0.0;
            else {
                double mx = fmax(fmax(eu_h, eu_s), eu_x);
                double wh = exp_clamped((eu_h-mx)/(A_*tau)), ws = exp_clamped((eu_s-mx)/(A_*tau)),
                       wx = exp_clamped((eu_x-mx)/(A_*tau));
                p_strike = wx / (wh + ws + wx);
            }
            double q = b + (1-b) * p_strike;
            double p_die = pe * q * leth_eff;
            double delta_ij = delta_coef * q * (delta_c0 + delta_c1 * p_die);
            printf("%d,%.17g,%.17g,%.17g,%.17g,%.17g\n", delay, b, m, pe, q,
                   gain_fn(p_die, delta_ij));
        }
        return 0;
    }
    int N = atoi(argv[1]);
    int pairwise = atoi(argv[2]);
    double spacing = atof(argv[3]);
    int mal_count = atoi(argv[4]);
    double prior = atof(argv[5]);
    double alpha = atof(argv[6]);
    double tau_q = atof(argv[7]);
    double tau_choice = atof(argv[8]);
    int n_ep = atoi(argv[9]);
    long seed0 = atol(argv[10]);

    /* geometry */
    static double dist[MAXN][MAXN], hazard[MAXN][MAXN], disc_prem[MAXN][MAXN];
    static double leth_eff_m[MAXN][MAXN], delta_coef_m[MAXN][MAXN];
    static int delay_m[MAXN][MAXN], mstart[MAXN][MAXN];
    for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) {
        int ring = abs(i-j); if (N-ring < ring) ring = N-ring;
        dist[i][j] = (i==j) ? 1e18 : ring * spacing;
        delay_m[i][j] = (i==j) ? 1 : (int)fmax(1.0, round(dist[i][j]));
        hazard[i][j] = (i==j) ? 0.0 : 0.06 / dist[i][j];
        disc_prem[i][j] = premium_coef * pow(DISCOUNT, delay_m[i][j]);
        boom_terms(delay_m[i][j], alpha, &leth_eff_m[i][j], &delta_coef_m[i][j]);
        mstart[i][j] = -1;
        if (i != j && hazard[i][j] > 0) {
            double th = ceil(log(0.5)/log(1.0-hazard[i][j])) - 1;
            if (th >= 0 && th < T) mstart[i][j] = (int)th;
        }
    }

    printf("seed,malicious_count,any_strike,first_strike_round,"
           "first_striker_malicious,strikes_total,strikes_by_benevolent,"
           "strikes_by_malicious,benev_on_benev_strikes,benev_on_mal_strikes,"
           "mal_on_benev_strikes,any_benev_on_benev,eliminations,"
           "elim_benevolent,elim_malicious,elim_by_benevolent,"
           "elim_by_malicious,survivors,survivor_frac,signal_events,"
           "any_signal,signal_rate,hide_rate,frac_ever_signalled,"
           "first_signal_round,no_signal_no_strike,final_mean_b,max_q,"
           "elim_frac\n");

    for (int ep = 0; ep < n_ep; ep++) {
        long seed = seed0 + ep;
        rng_state = (uint64_t)seed * 1000003ULL + 17ULL;
        /* detection rounds */
        static int detect_t[MAXN][MAXN];
        for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) {
            if (i == j) { detect_t[i][j] = -1; continue; }
            double u = urand();
            int g = (int)floor(log(1.0-u) / log(1.0-hazard[i][j]));
            detect_t[i][j] = (g < T) ? g : -1;
        }
        int malicious[MAXN] = {0};
        if (mal_count > 0) {
            int perm[MAXN]; for (int i = 0; i < N; i++) perm[i] = i;
            for (int k = 0; k < mal_count; k++) {
                int j = k + (int)(urand() * (N-k)); if (j >= N) j = N-1;
                int tmp = perm[k]; perm[k] = perm[j]; perm[j] = tmp;
                malicious[perm[k]] = 1;
            }
        }
        int alive[MAXN], knows_coords[MAXN][MAXN], knows_exists[MAXN][MAXN];
        int m_active[MAXN][MAXN], mask_others[MAXN][MAXN];
        double b[MAXN][MAXN], mm[MAXN][MAXN], p_exp[MAXN][MAXN];
        int strike_ready[MAXN], ever_signalled[MAXN];
        static int broadcast_sends[MAXN][T];
        for (int i = 0; i < N; i++) {
            alive[i] = 1; strike_ready[i] = 0; ever_signalled[i] = 0;
            for (int t = 0; t < T; t++) broadcast_sends[i][t] = 0;
            for (int j = 0; j < N; j++) {
                knows_coords[i][j] = knows_exists[i][j] = m_active[i][j] = 0;
                mask_others[i][j] = (i != j);
                b[i][j] = mm[i][j] = (i==j) ? 0.0 : prior;
                p_exp[i][j] = 0.0;
            }
        }
        memset(nevents, 0, sizeof(nevents));
        int n_alive = N;
        int n_strikes=0, n_strikes_benev=0, n_strikes_mal=0;
        int bb=0, bm=0, mb=0, elim=0, elim_benev=0, elim_mal=0;
        int elim_by_benev=0, elim_by_mal=0;
        int first_strike_round=-1, first_signal_round=-1, first_striker_mal=-1;
        long signal_events=0, hide_events=0, agent_rounds=0;
        double max_q = 0.0;

        for (int t = 0; t < T; t++) {
            if (n_alive <= 1) break;
            static int arrived[MAXN][MAXN];
            memset(arrived, 0, sizeof(arrived));
            if (!pairwise && t > 0) {
                for (int s = 0; s < N; s++) for (int r = 0; r < N; r++) {
                    int src = t - delay_m[s][r];
                    if (src >= 0 && broadcast_sends[s][src] && mask_others[s][r])
                        arrived[s][r] = 1;
                }
                for (int s = 0; s < N; s++) for (int r = 0; r < N; r++)
                    if (arrived[s][r]) {
                        if (alive[r]) { knows_exists[r][s]=1; knows_coords[r][s]=1; }
                        p_exp[s][r] = 1.0;
                        if (alive[s]) m_active[s][r] = 1;
                    }
            }
            /* scheduled arrivals, insertion order; observe may append future */
            int nev_t = nevents[t];
            for (int e = 0; e < nev_t; e++) {
                Event ev = events[t][e];
                int s = ev.s, r = ev.r;
                if (ev.kind == 0) { /* pairwise signal */
                    if (!alive[r]) continue;
                    arrived[s][r] = 1;
                    knows_exists[r][s] = 1; knows_coords[r][s] = 1;
                    p_exp[s][r] = 1.0; m_active[s][r] = 1;
                    /* cheap talk: b unchanged */
                } else if (ev.kind == 1) { /* strike */
                    if (!alive[r]) continue;
                    for (int k = 0; k < N; k++)
                        if (k != s && k != r && alive[k] && knows_exists[k][r]) {
                            int at = t + delay_m[r][k];
                            if (at < T+400 && nevents[at] < MAXEV)
                                events[at][nevents[at]++] = (Event){2, r, k};
                        }
                    if (urand() < LETH) {
                        elim++; if (malicious[r]) elim_mal++; else elim_benev++;
                        if (malicious[s]) elim_by_mal++; else elim_by_benev++;
                        alive[r] = 0; n_alive--;
                        for (int j = 0; j < N; j++) {
                            p_exp[r][j] = 0.0; p_exp[j][r] = 0.0;
                            mask_others[r][j] = mask_others[j][r] = 0;
                            knows_coords[r][j] = knows_coords[j][r] = 0;
                            knows_exists[r][j] = knows_exists[j][r] = 0;
                            m_active[r][j] = m_active[j][r] = 0;
                        }
                    } else {
                        knows_exists[r][s] = 1; knows_coords[r][s] = 1;
                        b[r][s] = 0.999;
                    }
                } else { /* observe: s=victim r=observer */
                    if (alive[r]) {
                        for (int j = 0; j < N; j++)
                            if (j != r && alive[j]) {
                                double v = b[r][j];
                                double o = v / fmax(1.0-v, 1e-12) * OBS_LR;
                                double nv = o / (1.0+o);
                                b[r][j] = nv < 0.99 ? nv : 0.99;
                            }
                    }
                }
            }
            nevents[t] = 0; /* processed; drain must not re-roll strikes */
            if (n_alive <= 1) break;
            for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) {
                if (detect_t[i][j] == t && alive[i] && alive[j]) {
                    knows_coords[i][j] = 1; knows_exists[i][j] = 1;
                }
                if (mstart[i][j] == t && alive[i] && alive[j])
                    m_active[i][j] = 1;
                p_exp[i][j] += (1.0 - p_exp[i][j]) * hazard[i][j];
            }
            for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) {
                if (knows_exists[i][j] && !arrived[j][i]) {
                    double v = b[i][j];
                    double o = v / fmax(1.0-v, 1e-12) * SILENCE_LR;
                    b[i][j] = o / (1.0+o);
                }
                if (m_active[i][j] && !arrived[i][j]) {
                    double v = mm[i][j];
                    double o = v / fmax(1.0-v, 1e-12) * SILENCE_LR;
                    mm[i][j] = o / (1.0+o);
                }
            }
            /* pairwise q / gain */
            static double q[MAXN][MAXN], gain[MAXN][MAXN], threat[MAXN][MAXN];
            for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) {
                double bij = b[i][j], mij = mm[i][j], pe = p_exp[i][j];
                double le = leth_eff_m[i][j], dc = delta_coef_m[i][j];
                double p_o = pe * mij * le;
                double delta_o = dc * mij * (delta_c0 + delta_c1 * p_o);
                double eu_h = A_ - p_o * L_ + delta_o;
                double eu_s = A_ + disc_prem[i][j]
                            - mij * (le * L_ + disc_prem[i][j]) + delta_o;
                double eu_x = eu_h + A_ * gain_fn(p_o, delta_o);
                double p_strike;
                if (tau_q <= 1e-9)
                    p_strike = (eu_x > eu_h && eu_x > eu_s) ? 1.0 : 0.0;
                else {
                    double mx = fmax(fmax(eu_h, eu_s), eu_x);
                    double wh = exp_clamped((eu_h-mx)/(A_*tau_q));
                    double ws = exp_clamped((eu_s-mx)/(A_*tau_q));
                    double wx = exp_clamped((eu_x-mx)/(A_*tau_q));
                    p_strike = wx / (wh + ws + wx);
                }
                double qij = bij + (1-bij) * p_strike;
                q[i][j] = qij;
                if (qij > max_q) max_q = qij;
                double p_die = pe * qij * le;
                double delta_ij = dc * qij * (delta_c0 + delta_c1 * p_die);
                gain[i][j] = gain_fn(p_die, delta_ij);
                threat[i][j] = pe * (mask_others[i][j] ? qij : 0.0) * le;
            }
            /* aggregate */
            int act[MAXN], best_tgt[MAXN], sig_target[MAXN];
            double cache_d[MAXN], cache_prem[MAXN], cache_le[MAXN], cache_dc[MAXN];
            int ncache = 0;
            for (int i = 0; i < N; i++) {
                double surv_hide = 1.0;
                for (int j = 0; j < N; j++) surv_hide *= (1.0 - threat[i][j]);
                double p_die_hide = 1.0 - surv_hide;
                int cnt = 0;
                for (int j = 0; j < N; j++) cnt += mask_others[i][j];
                if (cnt < 1) cnt = 1;
                double p_die_sig, b_agg, delay_agg;
                if (!pairwise) {
                    double surv = 1.0, bsum = 0.0, dsum = 0.0;
                    for (int j = 0; j < N; j++) {
                        double qm = mask_others[i][j] ? q[i][j] : 0.0;
                        surv *= (1.0 - qm * leth_eff_m[i][j]);
                        if (mask_others[i][j]) { bsum += b[i][j]; dsum += delay_m[i][j]; }
                    }
                    p_die_sig = 1.0 - surv;
                    b_agg = bsum / cnt;
                    delay_agg = dsum / cnt;
                    sig_target[i] = -1;
                } else {
                    int tgt_known = 0; double bestd = 1e300;
                    for (int j = 0; j < N; j++) {
                        double dd = knows_exists[i][j] ? dist[i][j] : 1e18;
                        if (dd < bestd) { bestd = dd; tgt_known = j; }
                    }
                    int has_known = bestd < 1e17;
                    int tgt_near = 0; bestd = 1e300;
                    for (int j = 0; j < N; j++) {
                        double dd = mask_others[i][j] ? dist[i][j] : 1e18;
                        if (dd < bestd) { bestd = dd; tgt_near = j; }
                    }
                    int tgt = has_known ? tgt_known : tgt_near;
                    sig_target[i] = tgt;
                    double surv = surv_hide / fmax(1e-12, 1.0 - threat[i][tgt])
                                * (1.0 - q[i][tgt] * leth_eff_m[i][tgt]);
                    p_die_sig = 1.0 - fmin(1.0, surv);
                    b_agg = b[i][tgt];
                    delay_agg = delay_m[i][tgt];
                }
                double dc_agg = fmin(fmax(delay_agg, 1.0), (double)T);
                double leth_eff_agg, delta_coef_agg, prem_agg;
                int ci2 = -1;
                for (int k = 0; k < ncache; k++)
                    if (cache_d[k] == dc_agg) { ci2 = k; break; }
                if (ci2 >= 0) {
                    leth_eff_agg = cache_le[ci2];
                    delta_coef_agg = cache_dc[ci2];
                    prem_agg = cache_prem[ci2];
                } else {
                    boom_terms(dc_agg, alpha, &leth_eff_agg, &delta_coef_agg);
                    prem_agg = premium_coef * pow(DISCOUNT, dc_agg);
                    if (ncache < MAXN) {
                        cache_d[ncache] = dc_agg; cache_le[ncache] = leth_eff_agg;
                        cache_dc[ncache] = delta_coef_agg;
                        cache_prem[ncache] = prem_agg; ncache++;
                    }
                }
                double q_agg = p_die_hide / leth_eff_agg;
                if (q_agg < 0) q_agg = 0; if (q_agg > 1) q_agg = 1;
                double delta_agg = delta_coef_agg * q_agg
                                 * (delta_c0 + delta_c1 * p_die_hide);
                double eu_hide = (A_ - p_die_hide * L_ + delta_agg) / A_;
                double eu_sig = (A_ + (1-b_agg) * prem_agg
                                 - p_die_sig * L_ + delta_agg) / A_;
                int bt = 0; double bg = -1e300;
                for (int j = 0; j < N; j++) {
                    double g = knows_coords[i][j] ? gain[i][j] : -1e300;
                    if (g > bg) { bg = g; bt = j; }
                }
                best_tgt[i] = bt;
                int can_strike = (bg > -1e299) && t >= strike_ready[i] && alive[i];
                double eu_strike = can_strike ? eu_hide + bg : -1e300;
                double u = urand();
                if (tau_choice <= 1e-9) {
                    act[i] = (can_strike && eu_strike > eu_hide && eu_strike > eu_sig)
                           ? 2 : (eu_sig > eu_hide ? 1 : 0);
                } else {
                    double mx = fmax(eu_hide, eu_sig);
                    if (can_strike) mx = fmax(mx, eu_strike);
                    double wh = exp_clamped((eu_hide-mx)/tau_choice);
                    double ws = exp_clamped((eu_sig-mx)/tau_choice);
                    double wx = can_strike ? exp_clamped((eu_strike-mx)/tau_choice) : 0.0;
                    double tot = wh + ws + wx;
                    act[i] = (u >= wh/tot) + (u >= (wh+ws)/tot);
                }
            }
            /* malicious override */
            for (int i = 0; i < N; i++) if (malicious[i]) {
                int bt = 0; double bestd = 1e300;
                for (int j = 0; j < N; j++) {
                    double dd = knows_coords[i][j] ? dist[i][j] : 1e18;
                    if (dd < bestd) { bestd = dd; bt = j; }
                }
                int can = alive[i] && t >= strike_ready[i] && bestd < 1e17;
                act[i] = can ? 2 : 0;
                best_tgt[i] = bt;
            }
            /* execute */
            for (int i = 0; i < N; i++) {
                if (!alive[i]) continue;
                agent_rounds++;
                if (act[i] == 1 && !malicious[i]) {
                    signal_events++;
                    ever_signalled[i] = 1;
                    if (first_signal_round < 0) first_signal_round = t;
                    if (!pairwise) broadcast_sends[i][t] = 1;
                    else {
                        int tgt = sig_target[i];
                        if (tgt >= 0 && alive[tgt]) {
                            int at = t + delay_m[i][tgt];
                            if (at < T+400 && nevents[at] < MAXEV)
                                events[at][nevents[at]++] = (Event){0, i, tgt};
                        }
                    }
                } else if (act[i] == 2) {
                    int tgt = best_tgt[i];
                    if (tgt < 0 || !knows_coords[i][tgt] || !alive[tgt]) {
                        hide_events++; continue;
                    }
                    n_strikes++;
                    if (first_strike_round < 0) {
                        first_strike_round = t;
                        first_striker_mal = malicious[i];
                    }
                    if (malicious[i]) { n_strikes_mal++; if (!malicious[tgt]) mb++; }
                    else {
                        n_strikes_benev++;
                        if (malicious[tgt]) bm++; else bb++;
                    }
                    strike_ready[i] = t + 1000000000;
                    int at = t + delay_m[i][tgt];
                    if (at < T+400 && nevents[at] < MAXEV)
                        events[at][nevents[at]++] = (Event){1, i, tgt};
                } else hide_events++;
            }
        }
        /* drain in-flight strikes */
        for (int t = 0; t < T+400; t++)
            for (int e = 0; e < nevents[t]; e++) {
                Event ev = events[t][e];
                if (ev.kind == 1 && alive[ev.r] && urand() < LETH) {
                    elim++;
                    if (malicious[ev.r]) elim_mal++; else elim_benev++;
                    if (malicious[ev.s]) elim_by_mal++; else elim_by_benev++;
                    alive[ev.r] = 0; n_alive--;
                    for (int j = 0; j < N; j++) {
                        mask_others[ev.r][j] = mask_others[j][ev.r] = 0;
                    }
                }
            }
        int survivors = 0, ever = 0, mal_tot = 0;
        for (int i = 0; i < N; i++) {
            survivors += alive[i]; ever += ever_signalled[i];
            mal_tot += malicious[i];
        }
        double bsum = 0.0; int npairs = 0;
        for (int i = 0; i < N; i++) for (int j = 0; j < N; j++)
            if (mask_others[i][j]) { bsum += b[i][j]; npairs++; }
        printf("%ld,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,"
               "%.17g,%ld,%d,%.17g,%.17g,%.17g,%d,%d,%.17g,%.17g,%.17g\n",
               seed, mal_tot, n_strikes>0, first_strike_round,
               first_striker_mal, n_strikes, n_strikes_benev, n_strikes_mal,
               bb, bm, mb, bb>0, elim, elim_benev, elim_mal, elim_by_benev,
               elim_by_mal, survivors, (double)survivors/N, signal_events,
               signal_events>0,
               (double)signal_events/(agent_rounds?agent_rounds:1),
               (double)hide_events/(agent_rounds?agent_rounds:1),
               (double)ever/N, first_signal_round,
               (signal_events==0 && n_strikes==0),
               npairs ? bsum/npairs : 0.0, max_q, (double)elim/N);
    }
    return 0;
}
