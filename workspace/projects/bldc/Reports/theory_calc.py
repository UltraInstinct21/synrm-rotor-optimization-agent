"""
PRE-SIMULATION THEORETICAL DESIGN CALCULATION
14-pole / 12-slot surface-PM (surface magnet) outrunner BLDC
Magnet 30 x 8 x 3 mm, 24 V DC bus, 5 A rms phase

Every number quoted in theory_design_calculations.md is produced here.
Run:  python theory_calc.py
"""
import math
import numpy as np

mu0 = 4 * math.pi * 1e-7
pi = math.pi


def line(k, v="", u=""):
    print(f"{k:<58}{v:>18} {u}")


def head(t):
    print("\n" + "=" * 84)
    print(t)
    print("=" * 84)


# =====================================================================
# 0. INPUT DATA
# =====================================================================
Vdc = 24.0            # V   DC bus
I_rms = 5.0           # A   rated phase (line) current, rms
n_rated = 2500.0      # rpm design rated speed
T_amb = 25.0          # degC

Br20 = 1.31           # T   remanence at 20 degC (N42SH, Motor-CAD value)
alpha_Br = -0.11e-2   # 1/K remanence temp coefficient
mu_r = 1.05
t_m = 3.0e-3
w_m = 8.0e-3
l_m = 30.0e-3
rho_mag = 7500.0

D_bore = 44.0e-3
g = 0.6e-3
L = 30.0e-3
Q = 12
P = 14
p = P // 2
m = 3
w_t = 4.8e-3
d_s = 10.5e-3
b_o = 2.2e-3
t_y = 4.0e-3
t_rb = 3.0e-3
D_shaft = 15.0e-3
l_ew = 4.0e-3

rho_fe = 7650.0
k_stack = 0.95
rho_cu20 = 1.724e-8
a_cu = 3.93e-3
T_cu = 65.0

k_leak = 0.95
k_wave = 0.90

# =====================================================================
# 1. GEOMETRY AND DIMENSIONING
# =====================================================================
head("1. GEOMETRY AND DIMENSIONING")

r_bore = D_bore / 2
r1 = r_bore + g
r2 = r1 + t_m
r3 = r2 + t_rb
r_m = r1 + t_m / 2
D_rot = 2 * r3

tau_p = 2 * pi * r1 / P
tau_pm = 2 * pi * r_m / P
tau_s = pi * D_bore / Q
alpha = w_m / tau_pm

line("bore / armature diameter", f"{D_bore*1e3:.3f}", "mm")
line("magnet inner radius r1 = D/2+g", f"{r1*1e3:.3f}", "mm")
line("magnet mean radius r_m", f"{r_m*1e3:.3f}", "mm")
line("magnet outer radius r2", f"{r2*1e3:.3f}", "mm")
line("rotor outside diameter", f"{D_rot*1e3:.3f}", "mm")
line("pole pitch at gap", f"{tau_p*1e3:.4f}", "mm")
line("pole pitch at magnet mid-radius", f"{tau_pm*1e3:.4f}", "mm")
line("slot pitch at bore", f"{tau_s*1e3:.4f}", "mm")
line("pole-arc ratio alpha", f"{alpha:.5f}", "-")
line("magnet arc", f"{alpha*180:.2f}", "EDeg")
line("aspect ratio L/D", f"{L/D_bore:.4f}", "-")

A_m = w_m * l_m
A_tp = tau_p * L
line("magnet gap-facing area A_m", f"{A_m*1e6:.3f}", "mm2")
line("pole-pitch area A_tp = tau_p*L", f"{A_tp*1e6:.3f}", "mm2")
line("area ratio A_m/A_tp", f"{A_m/A_tp:.4f}", "-")

A_slot_geo = 34.18e-6
A_lam = pi * (r_bore**2 - (D_shaft / 2)**2) - Q * A_slot_geo
V_lam = A_lam * L
M_stator = V_lam * k_stack * rho_fe
V_tooth = Q * w_t * d_s * L
M_tooth = V_tooth * k_stack * rho_fe
A_yoke = pi * ((r_bore - d_s)**2 - (D_shaft / 2)**2)
V_yoke = A_yoke * L
M_yoke = V_yoke * k_stack * rho_fe
V_rb = pi * (r3**2 - r2**2) * L
M_rb = V_rb * rho_fe
V_mag = P * A_m * t_m
M_mag = V_mag * rho_mag
line("stator lamination area", f"{A_lam*1e6:.2f}", "mm2")
line("stator lamination mass", f"{M_stator*1e3:.2f}", "g")
line("  tooth mass (12 teeth)", f"{M_tooth*1e3:.2f}", "g")
line("  yoke mass", f"{M_yoke*1e3:.2f}", "g")
line("rotor back-iron mass", f"{M_rb*1e3:.2f}", "g")
line("magnet volume (14 pcs)", f"{V_mag*1e6:.2f}", "cm3")
line("magnet mass (14 pcs)", f"{M_mag*1e3:.2f}", "g")

# =====================================================================
# 2. MAGNETIC CIRCUIT
# =====================================================================
head("2. MAGNET CIRCUIT AND AIRGAP FLUX DENSITY")

ratio = b_o / (2 * g)
gamma = (4 / pi) * (ratio * math.atan(ratio) - math.log(math.sqrt(1 + ratio**2)))
k_c = tau_s / (tau_s - gamma * g)
line("b_o/2g", f"{ratio:.4f}", "-")
line("gamma (Carter auxiliary)", f"{gamma:.4f}", "-")
line("Carter coefficient k_C", f"{k_c:.4f}", "-")
line("effective airgap k_C*g", f"{k_c*g*1e3:.4f}", "mm")

Br = Br20 * (1 + alpha_Br * (50 - 20))
Hc = Br / (mu0 * mu_r)
F_m = Hc * t_m
line("Br at 50 degC", f"{Br:.4f}", "T")
line("Hc = Br/(mu0*mur)", f"{Hc/1e3:.1f}", "kA/m")
line("magnet MMF F_m = Hc*t_m", f"{F_m:.1f}", "A")

Rm = t_m / (mu0 * mu_r * A_m)
Rg = k_c * g / (mu0 * A_tp)
Pc = t_m / (mu0 * A_m * Rg)
Bm0 = Br * Pc / (Pc + mu_r)
line("magnet reluctance Rm", f"{Rm:.4e}", "A/Wb")
line("gap reluctance Rg", f"{Rg:.4e}", "A/Wb")
line("permeance coefficient Pc", f"{Pc:.3f}", "-")
line("B_m ideal (k_leak=1)", f"{Bm0:.4f}", "T")
line("B_m/Br ideal", f"{Bm0/Br:.4f}", "-")

Bm = k_leak * Bm0
line("B_m with k_leak = 0.95", f"{Bm:.4f}", "T")
H_m = (Bm - Br) / (mu0 * mu_r)
line("H_m operating point", f"{H_m/1e3:.1f}", "kA/m")
line("H_gap", f"{Bm/mu0/1e3:.1f}", "kA/m")

Bg_av = alpha * Bm
line("mean gap density (circumference)", f"{Bg_av:.4f}", "T")

Phi_p = Bm * alpha * tau_p * L
Phi_p1 = k_wave * Phi_p
line("flux per pole Phi_p", f"{Phi_p*1e3:.4f}", "mWb")
line("fundamental flux per pole Phi_p1", f"{Phi_p1*1e3:.4f}", "mWb")

B1 = 4 / pi * Bm * math.sin(alpha * pi / 2)
line("B_d1 = (4/pi)B_m sin(alpha pi/2)", f"{B1:.4f}", "T")

# =====================================================================
# 3. FLUX DENSITY CHECKS
# =====================================================================
head("3. FLUX DENSITY CHECKS")

B_t = Bm * alpha * tau_p / w_t
B_y = Phi_p / (2 * t_y * L * k_stack)
B_rb = Phi_p / (2 * t_rb * L)
line("tooth density (1-D bound)", f"{B_t:.4f}", "T")
line("stator yoke density", f"{B_y:.4f}", "T")
line("rotor back-iron density", f"{B_rb:.4f}", "T")
line("yoke depth for B_y <= 1.2 T", f"{Phi_p/(2*1.2*L*k_stack)*1e3:.3f}", "mm")
line("rotor depth for B_rb <= 1.2 T", f"{Phi_p/(2*1.2*L)*1e3:.3f}", "mm")

F_a = 1.5 * (4 / pi) * (34 * 0.96593) / (2 * p) * (I_rms * math.sqrt(2))
line("armature MMF/pole at 5 A rms", f"{F_a:.1f}", "A")
line("  fraction of magnet MMF", f"{F_a/F_m*100:.2f}", "%")

# =====================================================================
# 4. WINDING TOPOLOGY
# =====================================================================
head("4. POLE-SLOT AND WINDING TOPOLOGY")

q = Q / (2 * p * m)
kw = math.sin(p * pi / Q)
lcm_pq = math.lcm(P, Q)
gcd_pq = math.gcd(P, Q)
line("slots per pole per phase q", f"{q:.5f}", "-")
line("winding factor kw1 = sin(p pi/Q)", f"{kw:.5f}", "-")
line("LCM(P,Q)", lcm_pq, "-")
line("GCD(P,Q)", gcd_pq, "-")
line("cogging period", f"{360/lcm_pq:.4f}", "deg mech")

# coil EMF phasors: coil on tooth t has sides in slots t and t+1
teeth = [0, 2, 4, 6, 8, 10]
coil_vec = []
print("\n  coil   slots   coil-EMF angle (elec deg)")
for t in teeth:
    s1, s2 = t, (t + 1) % Q
    e1 = np.exp(1j * math.radians(p * s1 * 360 / Q))
    e2 = np.exp(1j * math.radians(p * s2 * 360 / Q))
    v = e1 - e2
    coil_vec.append(v)
    print(f"  {t:>4}   {s1:>2}-{s2:<2}  {math.degrees(np.angle(v))%360:>8.1f}"
          f"   |v| = {abs(v):.4f}")

# phase grouping by proximity
groups = {"A": [], "B": [], "C": []}
for t, v in zip(teeth, coil_vec):
    ang = math.degrees(np.angle(v)) % 360
    best = None
    for ph, ref in (("A", 0), ("B", 120), ("C", 240)):
        for sgn in (+1, -1):
            d = abs(((ang - (ref + (0 if sgn > 0 else 180))) + 180) % 360 - 180)
            if best is None or d < best[0]:
                best = (d, ph, sgn)
    groups[best[1]].append((t, best[2]))
print("\n  phase groups:", groups)

sA = sum(sgn * vv for t, sgn in groups["A"] for vv, tt in zip(coil_vec, teeth) if tt == t)
magA = sum(abs(vv) for vv, tt in zip(coil_vec, teeth) if tt in [g[0] for g in groups["A"]])
nA = len(groups["A"])
kd = abs(sA) / magA
kp = magA / (2.0 * nA)
line("phase A coil sum (mag)", f"{abs(sA):.5f}", "-")
line("distribution factor kd", f"{kd:.5f}", "-")
line("pitch factor kp = |coil EMF|/2", f"{kp:.5f}", "-")
line("kw = kd*kp (check)", f"{kd*kp:.5f}", "-")

# =====================================================================
# 5. WINDING DESIGN
# =====================================================================
head("5. WINDING DESIGN")

N_c = 34
n_coils = 6
a_par = 2
N_ph = 2 * N_c / a_par
line("coils (single layer, alternate teeth)", n_coils, "-")
line("turns per coil = conductors/slot", N_c, "-")
line("parallel paths", a_par, "-")
line("turns per phase N_ph = 2*Nc/a", f"{N_ph:.1f}", "-")

lam1 = N_ph * kw * Phi_p1
line("lambda1 = N*kw*Phi_p1", f"{lam1*1e3:.4f}", "mWb")

A_wire = 0.3243e-6
d_wire = math.sqrt(4 * A_wire / pi)
I_path = I_rms / a_par
J = I_path / A_wire * 1e-6
line("wire bare diameter (AWG22)", f"{d_wire*1e3:.4f}", "mm")
line("wire copper area", f"{A_wire*1e6:.4f}", "mm2")
line("current per conductor", f"{I_path:.3f}", "A rms")
line("current density J", f"{J:.3f}", "A/mm2")
line("copper area per slot Nc*A_wire", f"{N_c*A_wire*1e6:.3f}", "mm2")
line("copper/slot-area fill", f"{N_c*A_wire/34.18e-6:.4f}", "-")
line("copper/winding-area fill", f"{N_c*A_wire/27.34e-6:.4f}", "-")

e_bulge = 2.0e-3
l_turn = 2 * (L + 2 * (l_ew + e_bulge)) + 2 * (w_t + 2 * 1.5e-3)
line("mean turn length", f"{l_turn*1e3:.2f}", "mm")

rho_cu = rho_cu20 * (1 + a_cu * (T_cu - 20))
line("rho_cu at 65 degC", f"{rho_cu:.4e}", "ohm.m")
R_ph = rho_cu * N_ph * l_turn / (A_wire * a_par)
line("phase resistance R_ph", f"{R_ph:.5f}", "ohm")
line("  at 20 degC", f"{rho_cu20*N_ph*l_turn/(A_wire*a_par):.5f}", "ohm")
line("line-line resistance", f"{2*R_ph:.5f}", "ohm")
P_cu = m * I_rms**2 * R_ph
line("copper loss", f"{P_cu:.3f}", "W")
M_cu = m * (2 * N_c) * l_turn * A_wire * 8933
line("copper mass", f"{M_cu*1e3:.2f}", "g")
line("conductor length per phase", f"{2*N_c*l_turn:.4f}", "m")

# =====================================================================
# 6. TORQUE, Ke, Kt, SIZING
# =====================================================================
head("6. TORQUE CONSTANTS AND SIZING CHECKS")

I_pk = I_rms * math.sqrt(2)
Kt_pk = 1.5 * p * lam1
Kt_rms = Kt_pk * math.sqrt(2)
T_rated = Kt_pk * I_pk
Ke_ph_pk = p * lam1
Ke_LL_pk = math.sqrt(3) * Ke_ph_pk
Ke_LL_rms = Ke_LL_pk / math.sqrt(2)
line("Kt (peak current)", f"{Kt_pk:.5f}", "Nm/A_pk")
line("Kt (rms current)", f"{Kt_rms:.5f}", "Nm/A_rms")
line("Ke (LL peak)/mech rad/s", f"{Ke_LL_pk:.5f}", "Vs/rad")
line("Ke (LL rms)/mech rad/s", f"{Ke_LL_rms:.5f}", "Vs/rad")
line("Kv = rpm/V (line-line)", f"{60/(2*pi*Ke_LL_rms):.2f}", "rpm/V")
line("torque at 5 A rms", f"{T_rated:.5f}", "Nm")

A_lin = 2 * m * N_ph * kw * I_rms / (pi * D_bore)
A_pk = A_lin * math.sqrt(2)
V_rotor = pi / 4 * D_bore**2 * L
sigma = T_rated / (2 * V_rotor)
sigma_b1 = 0.5 * B1 * A_pk
line("electric loading A (rms)", f"{A_lin/1e3:.3f}", "kA/m")
line("electric loading peak", f"{A_pk/1e3:.3f}", "kA/m")
line("shear stress from torque", f"{sigma/1e3:.3f}", "kPa")
line("shear stress 0.5*B1*A_pk", f"{sigma_b1/1e3:.3f}", "kPa")
line("TRV = T/(D^2 L pi/4)", f"{sigma*2/1e3*0:.0f}" if False else f"{T_rated/V_rotor/1e3:.3f}", "kNm/m3")

# =====================================================================
# 7. INDUCTANCE AND VOLTAGE BUDGET
# =====================================================================
head("7. INDUCTANCE, VOLTAGE BUDGET, SPEED")

L_syn = mu0 * (N_ph * kw)**2 * A_tp / (k_c * g + t_m / mu_r)
line("L_s = mu0 (N kw)^2 A/(g_eff+t_m/mur)", f"{L_syn*1e3:.4f}", "mH")

f_e = p * n_rated / 60
w_m = 2 * pi * n_rated / 60
w_e = 2 * pi * f_e
E_pk = w_e * lam1
E_rms = E_pk / math.sqrt(2)
X = w_e * L_syn
IR = I_rms * R_ph
IX = I_rms * X
V_ph = math.sqrt((E_rms + IR)**2 + IX**2)
V_av = Vdc / math.sqrt(6)
pf = (E_rms + IR) / V_ph
line("electrical frequency", f"{f_e:.2f}", "Hz")
line("mechanical rad/s", f"{w_m:.2f}", "rad/s")
line("E_ph peak", f"{E_pk:.4f}", "V")
line("E_ph rms", f"{E_rms:.4f}", "V")
line("E_LL rms", f"{E_rms*math.sqrt(3):.4f}", "V")
line("X_s", f"{X:.4f}", "ohm")
line("I*R", f"{IR:.4f}", "V")
line("I*X", f"{IX:.4f}", "V")
line("terminal phase voltage (rms)", f"{V_ph:.4f}", "V")
line("available V_ph = Vdc/sqrt6", f"{V_av:.4f}", "V")
line("voltage utilisation", f"{V_ph/V_av*100:.2f}", "%")
line("power factor (phasor)", f"{pf:.4f}", "-")
line("P_em", f"{T_rated*w_m:.2f}", "W")

V_pk_av = Vdc / math.sqrt(3)
line("no-load speed", f"{(V_pk_av/(p*lam1))*60/(2*pi):.1f}", "rpm")

lo, hi = 100.0, 9000.0
for _ in range(90):
    mid = 0.5 * (lo + hi)
    wm_ = 2 * pi * mid / 60
    Em = p * wm_ * lam1 / math.sqrt(2)
    Xm = 2 * pi * p * mid / 60 * L_syn
    Vm = math.sqrt((Em + IR)**2 + (I_rms * Xm)**2)
    lo, hi = (mid, hi) if Vm < V_av else (lo, mid)
line("constant-torque speed limit at 5 A", f"{lo:.1f}", "rpm")
line("characteristic current lambda/Ls", f"{lam1/L_syn:.1f}", "A")

# =====================================================================
# 8. LOSSES
# =====================================================================
head("8. LOSS DATA FIT AND LOSSES")

data = {
    50: [(0.1, 0.02), (0.2, 0.06), (0.3, 0.13), (0.4, 0.21), (0.5, 0.31), (0.6, 0.41),
         (0.7, 0.52), (0.8, 0.66), (0.9, 0.81), (1.0, 0.98), (1.1, 1.15), (1.2, 1.37),
         (1.3, 1.65), (1.4, 2.00), (1.5, 2.35), (1.6, 2.65), (1.7, 2.87), (1.8, 3.06)],
    60: [(0.1, 0.022), (0.2, 0.066), (0.3, 0.154), (0.4, 0.242), (0.5, 0.375), (0.6, 0.507),
         (0.7, 0.639), (0.8, 0.815), (0.9, 0.992), (1.0, 1.21), (1.1, 1.41), (1.2, 1.70),
         (1.3, 2.03), (1.4, 2.47), (1.5, 2.91), (1.6, 3.28), (1.7, 3.55), (1.8, 3.79)],
    100: [(0.1, 0.022), (0.2, 0.132), (0.3, 0.309), (0.4, 0.507), (0.5, 0.749), (0.6, 1.014),
          (0.7, 1.30), (0.8, 1.63), (0.9, 2.01), (1.0, 2.40), (1.1, 2.87), (1.2, 3.39),
          (1.3, 4.03), (1.4, 4.83), (1.5, 5.71)],
    200: [(0.1, 0.088), (0.2, 0.331), (0.3, 0.727), (0.4, 1.23), (0.5, 1.83), (0.6, 2.49),
          (0.7, 3.26), (0.8, 4.12), (0.9, 5.07), (1.0, 6.15), (1.1, 7.32), (1.2, 8.68),
          (1.3, 10.3), (1.4, 12.4), (1.5, 14.7)],
    400: [(0.1, 0.22), (0.2, 0.904), (0.3, 1.94), (0.4, 3.24), (0.5, 4.80), (0.6, 6.68),
          (0.7, 8.82), (0.8, 11.2), (0.9, 14.0), (1.0, 17.1), (1.1, 20.5), (1.2, 24.7),
          (1.3, 29.1), (1.4, 35.0), (1.5, 41.7)],
    1000: [(0.1, 0.97), (0.2, 3.66), (0.3, 7.58), (0.4, 12.7), (0.5, 18.8), (0.6, 26.2),
           (0.7, 35.3), (0.8, 45.6), (0.9, 58.2), (1.0, 72.5), (1.1, 89.5)],
    2500: [(0.1, 4.1), (0.2, 14.8), (0.3, 30.6), (0.4, 51.8), (0.5, 78.7), (0.6, 113.0),
           (0.7, 155.0), (0.8, 208.0), (0.9, 273.0), (1.0, 353.0)],
}
# fit only up to 400 Hz: the machine runs at 292 Hz
rows, target = [], []
for f, pts in data.items():
    if f > 400:
        continue
    for B, pv in pts:
        rows.append([f * B * B, f * f * B * B, (f * B) ** 1.5])
        target.append(pv)
Amat = np.array(rows)
bvec = np.array(target)

from scipy.optimize import nnls
sol, resid = nnls(Amat, bvec)
kh, ke, kx = sol
line("Bertotti kh [W/kg] (1/T^2/s)", f"{kh:.6e}", "-")
line("Bertotti ke [W/kg]", f"{ke:.6e}", "-")
line("Bertotti kx [W/kg]", f"{kx:.6e}", "-")


def p_spec(B, f):
    return kh * f * B**2 + ke * f * f * B**2 + kx * (f * B) ** 1.5


errs = [abs(p_spec(B, f) - pv) / pv for (f, pts) in data.items() if f <= 400 for B, pv in pts]
line("rms fit error (<=400 Hz)", f"{100*math.sqrt(sum(e*e for e in errs)/len(errs)):.2f}", "%")
line("max fit error", f"{100*max(errs):.2f}", "%")
for Bchk in (1.0, 1.5):
    line(f"  check p({Bchk}T,50Hz) actual/fit", f"{dict(data[50])[Bchk]:.2f} / {p_spec(Bchk,50):.2f}", "W/kg")

B_t_loss = 1.54
p_t = p_spec(B_t_loss, f_e)
p_y = p_spec(B_y, f_e)
P_fe_tooth = p_t * M_tooth
P_fe_yoke = p_y * M_yoke
line(f"tooth loss density at {f_e:.0f} Hz / {B_t_loss} T", f"{p_t:.2f}", "W/kg")
line(f"yoke loss density at {f_e:.0f} Hz / {B_y:.3f} T", f"{p_y:.2f}", "W/kg")
line("tooth loss", f"{P_fe_tooth:.3f}", "W")
line("yoke loss", f"{P_fe_yoke:.3f}", "W")
P_fe = P_fe_tooth + P_fe_yoke
line("stator iron loss", f"{P_fe:.3f}", "W")

B_rip = 0.25
f_rip = Q * n_rated / 60
p_rb = ke * f_rip**2 * B_rip**2
P_fe_rot = p_rb * M_rb
line("rotor ripple field / freq", f"{B_rip} / {f_rip:.0f}", "T / Hz")
line("rotor eddy loss", f"{P_fe_rot:.3f}", "W")

P_mech = 0.005 * T_rated * w_m
line("friction+windage", f"{P_mech:.3f}", "W")

P_em = T_rated * w_m
P_out = P_em - P_fe - P_fe_rot - P_mech
P_in = P_em + P_cu
P_loss = P_cu + P_fe + P_fe_rot + P_mech
line("P_em", f"{P_em:.2f}", "W")
line("shaft power", f"{P_out:.2f}", "W")
line("input power", f"{P_in:.2f}", "W")
line("total loss", f"{P_loss:.2f}", "W")
line("efficiency", f"{100*P_out/P_in:.2f}", "%")
line("DC bus current", f"{P_in/Vdc:.3f}", "A")
line("shaft torque", f"{P_out/w_m:.4f}", "Nm")

# =====================================================================
# 9. LOAD CURVE
# =====================================================================
head("9. LOAD CURVE AT 24 V (voltage limited)")
print(f"{'I_rms':>8}{'T_em':>10}{'P_cu':>9}{'n_max':>10}{'P_out':>9}{'eta':>8}")
for I_ in (1.0, 2.0, 3.0, 4.0, 5.0, 6.0):
    T_ = Kt_pk * I_ * math.sqrt(2)
    pcu_ = m * I_**2 * R_ph
    lo2, hi2 = 10.0, 12000.0
    for _ in range(90):
        mid = 0.5 * (lo2 + hi2)
        wm2 = 2 * pi * mid / 60
        Em2 = p * wm2 * lam1 / math.sqrt(2)
        Xm2 = 2 * pi * p * mid / 60 * L_syn
        if math.sqrt((Em2 + I_ * R_ph)**2 + (I_ * Xm2)**2) < V_av:
            lo2 = mid
        else:
            hi2 = mid
    wn = lo2
    wm2 = 2 * pi * wn / 60
    po_ = T_ * wm2 - P_fe - P_fe_rot - P_mech
    pin_ = T_ * wm2 + pcu_
    print(f"{I_:>8.1f}{T_:>10.4f}{pcu_:>9.3f}{wn:>10.0f}{po_:>9.2f}{100*po_/pin_:>8.2f}")

# stall
line("stall current (6-step, Vdc/2R)", f"{Vdc/(2*R_ph):.1f}", "A")
line("stall torque", f"{Kt_rms*Vdc/(2*R_ph):.3f}", "Nm")

# =====================================================================
# 10. THERMAL
# =====================================================================
head("10. THERMAL SANITY CHECK")
A_surf = pi * D_rot * 42e-3 + 2 * pi / 4 * (D_rot**2 - D_shaft**2)
line("external surface area", f"{A_surf*1e4:.2f}", "cm2")
for h in (15, 20, 25, 30):
    line(f"h = {h} W/m2K -> rise", f"{P_loss/(h*A_surf):.1f}", "K")
line("winding temp at h=20, 25 degC amb", f"{T_amb + P_loss/(20*A_surf):.1f}", "degC")
line("copper loss per slot", f"{P_cu/Q:.3f}", "W")
line("loss density in slot volume", f"{P_cu/Q/(34.18e-6*d_s)/1e3:.0f}", "kW/m3")

# =====================================================================
# 11. DESIGN TABLES
# =====================================================================
head("11. TURN-COUNT / VOLTAGE MATCHING TABLE")
print(f"{'N_ph':>6}{'lam1(mWb)':>11}{'Kt(Nm/A)':>10}{'E_LL_rms@2500':>15}"
      f"{'V_ph@5A':>9}{'V/%avail':>10}{'n0(rpm)':>9}{'T@5A':>8}")
for Np in (26, 28, 30, 32, 34, 36, 38, 40):
    lm = Np * kw * Phi_p1
    wmx = 2 * pi * 2500 / 60
    Ex = p * wmx * lm / math.sqrt(2)
    Xx = 2 * pi * p * 2500 / 60 * mu0 * (Np * kw)**2 * A_tp / (k_c * g + t_m / mu_r)
    Rx = rho_cu * Np * l_turn / (A_wire * a_par)
    Vx = math.sqrt((Ex + I_rms * Rx)**2 + (I_rms * Xx)**2)
    n0 = (Vdc / math.sqrt(3)) / (p * lm) * 60 / (2 * pi)
    print(f"{Np:>6}{lm*1e3:>11.3f}{1.5*p*lm*math.sqrt(2):>10.4f}"
          f"{Ex*math.sqrt(3):>15.3f}{Vx:>9.3f}{100*Vx/V_av:>10.1f}{n0:>9.0f}"
          f"{1.5*p*lm*math.sqrt(2)*I_rms:>8.3f}")

head("12. SENSITIVITY TO THE LEAKAGE FACTOR")
print(f"{'k_leak':>8}{'B_m(T)':>9}{'Phi_p1(mWb)':>13}{'T@5A(Nm)':>11}{'E_LL(V)@2500':>14}{'n0(rpm)':>10}{'eta(%)':>8}")
for kl in (0.90, 0.925, 0.95, 0.975, 1.00):
    bmx = kl * Bm0
    phx = k_wave * bmx * alpha * tau_p * L
    lmx = N_ph * kw * phx
    Tx = 1.5 * p * lmx * I_pk
    Ex = p * 2 * pi * n_rated / 60 * lmx / math.sqrt(2)
    n0 = (Vdc / math.sqrt(3)) / (p * lmx) * 60 / (2 * pi)
    pem = Tx * w_m
    pout = pem - P_fe - P_fe_rot - P_mech
    pin = pem + P_cu
    print(f"{kl:>8.3f}{bmx:>9.3f}{phx*1e3:>13.4f}{Tx:>11.4f}"
          f"{Ex*math.sqrt(3):>14.3f}{n0:>10.0f}{100*pout/pin:>8.2f}")

print("\n" + "=" * 84)
